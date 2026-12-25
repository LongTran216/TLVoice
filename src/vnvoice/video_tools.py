"""Offline subtitle authoring and FFmpeg video dubbing/muxing utilities.

All timestamps are milliseconds; positions are ASS 1920x1080 canvas coordinates.
No network or AI service is used.
"""
from __future__ import annotations
from .task_runtime import TaskCancelled
from .runtime_diagnostics import find_executable, require_executable
import re
import os
import html
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Cue:
    start_ms: int
    end_ms: int
    text: str
    x: int = 960
    y: int = 970
    karaoke: bool = False
    speaker: str = ""

_TIME = re.compile(r'^(\d{1,3}):(\d{2}):(\d{2})[,.](\d{3})$')

def parse_time(value: str) -> int:
    match = _TIME.match(value.strip())
    if not match:
        raise ValueError(f'Timestamp không hợp lệ: {value}')
    h, m, s, ms = map(int, match.groups())
    if m > 59 or s > 59:
        raise ValueError(f'Timestamp không hợp lệ: {value}')
    return ((h * 60 + m) * 60 + s) * 1000 + ms

def srt_time(ms: int) -> str:
    if ms < 0: raise ValueError('Thời gian âm không hợp lệ')
    hours, rest = divmod(ms, 3600000)
    mins, rest = divmod(rest, 60000)
    secs, milli = divmod(rest, 1000)
    return f'{hours:02d}:{mins:02d}:{secs:02d},{milli:03d}'

def parse_srt(content: str) -> list[Cue]:
    content = content.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    blocks = re.split(r'\n\s*\n', content.strip())
    cues = []
    for block in blocks:
        if not block.strip(): continue
        lines = block.splitlines()
        if lines[0].strip().isdigit(): lines = lines[1:]
        if not lines or '-->' not in lines[0]:
            raise ValueError(f'Khối SRT thiếu timestamp: {block[:70]}')
        a, b = lines[0].split('-->', 1)
        start, end = parse_time(a), parse_time(b.strip().split()[0])
        if end <= start: raise ValueError('Thời gian kết thúc phải sau bắt đầu')
        text = '\n'.join(lines[1:]).strip()
        if not text: raise ValueError('Phụ đề trống')
        cues.append(Cue(start, end, text))
    return cues

def write_srt(cues: list[Cue], path: str | Path) -> Path:
    from .atomic_storage import write_text
    return write_text(path, '\n\n'.join(f'{i}\n{srt_time(c.start_ms)} --> {srt_time(c.end_ms)}\n{c.text}' for i, c in enumerate(cues, 1)) + '\n', encoding='utf-8-sig', create_parent=True)


def _ass_time(ms: int, *, start: bool = False) -> str:
    # ASS supports centiseconds only. Ceil starts to NEVER display before SRT start.
    cs = (ms + 9) // 10 if start else ms // 10
    h, r = divmod(cs, 360000)
    m, r = divmod(r, 6000)
    s, c = divmod(r, 100)
    return f'{h}:{m:02d}:{s:02d}.{c:02d}'

def _ass_escape(text: str) -> str:
    return text.replace('\\', r'\\').replace('{', r'\{').replace('}', r'\}').replace('\n', r'\N')

def parse_vtt(content: str) -> list[Cue]:
    """WebVTT with optional cue IDs, metadata and common timestamp precision."""
    content = content.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    lines = content.splitlines()
    if not lines or not re.fullmatch(r'WEBVTT(?:[ \t]+[^\r\n]*)?', lines[0]) or '-->' in lines[0]:
        raise ValueError('Không phải file WebVTT hợp lệ')
    blocks = re.split(r'\n\s*\n', '\n'.join(lines[1:]).strip())
    result = []
    for block in blocks:
        rows = block.splitlines()
        if not rows: continue
        first = rows[0].strip()
        if first in ('NOTE', 'STYLE', 'REGION') or re.match(r'^NOTE[ \t]', first): continue
        timing = next((i for i, row in enumerate(rows) if '-->' in row), -1)
        if timing < 0: continue
        a, b = rows[timing].split('-->', 1)
        def ms(value):
            value = value.strip().replace(',', '.')
            if re.fullmatch(r'\d{2}:\d{2}\.\d{3}', value): value = '00:' + value
            return parse_time(value)
        end_fields = b.split()
        if not end_fields: raise ValueError('WebVTT thiếu thời gian kết thúc')
        begin, finish = ms(a), ms(end_fields[0])
        if finish <= begin: raise ValueError('WebVTT có thời gian không hợp lệ')
        text = '\n'.join(rows[timing+1:]).strip()
        if text:
            plain = html.unescape(re.sub(r'<[^>]+>', '', text))
            if plain.strip(): result.append(Cue(begin, finish, plain))
    return result


def atomic_vtt_text(path: str | Path, content: str) -> Path:
    """Publish a complete UTF-8 file atomically, retaining prior output on failure."""
    from .atomic_storage import write_text
    return write_text(path, content, newline='\n', create_parent=True)


def write_vtt(cues: list[Cue], path: str | Path) -> Path:
    def stamp(ms): return srt_time(ms).replace(',', '.')
    blocks = []
    for c in cues:
        if type(c.start_ms) is not int or type(c.end_ms) is not int or not 0 <= c.start_ms < c.end_ms:
            raise ValueError('Timecode WebVTT không hợp lệ.')
        text = c.text.replace('\r\n', '\n').replace('\r', '\n').strip()
        if not text or re.search(r'\n[^\S\n]*\n', text):
            raise ValueError('WebVTT không hỗ trợ câu trống hoặc dòng trống trong câu.')
        blocks.append(f'{stamp(c.start_ms)} --> {stamp(c.end_ms)}\n{html.escape(text, quote=False)}')
    return atomic_vtt_text(path, 'WEBVTT\n\n' + '\n\n'.join(blocks) + '\n')


def parse_lrc(content: str) -> list[Cue]:
    """Read line-synchronized LRC. Final line defaults to 3 seconds."""
    entries = []
    for line in content.lstrip('\ufeff').splitlines():
        matches = list(re.finditer(r'\[(\d{1,3}):(\d{2})(?:\.(\d{1,3}))?\]', line))
        lyric = re.sub(r'\[[^]]*\]', '', line).strip()
        # Enhanced LRC word markers are timing metadata, not visible lyrics.
        lyric = re.sub(r'<\d{1,3}:\d{2}(?:\.\d{1,3})?>', '', lyric).strip()
        if not lyric: continue
        for m in matches:
            fractional = (m.group(3) or '0').ljust(3, '0')[:3]
            start = (int(m.group(1))*60 + int(m.group(2)))*1000 + int(fractional)
            entries.append((start, lyric))
    entries.sort(key=lambda t:t[0]); result=[]
    for i,(start, lyric) in enumerate(entries):
        end = entries[i+1][0] if i+1<len(entries) else start+3000
        if end>start: result.append(Cue(start,end,lyric))
    return result


def write_lrc(cues: list[Cue], path: str | Path) -> Path:
    target=Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    def stamp(ms):
        mins, rem=divmod(ms,60000)
        return f'[{mins:02d}:{rem//1000:02d}.{(rem%1000)//10:02d}]'
    target.write_text('\n'.join(stamp(c.start_ms)+c.text.replace('\n',' ') for c in cues)+'\n',encoding='utf-8')
    return target


def _ass_plain(text: str) -> str:
    text = re.sub(r'\{[^}]*\}', '', text)
    return text.replace(r'\N','\n').replace(r'\n','\n').replace(r'\h',' ')


def parse_ass(content: str) -> list[Cue]:
    """Import ASS/SSA dialogue and position overrides (other styling is not preserved)."""
    cues=[]; section=''; fields=[]
    for line in content.lstrip('\ufeff').splitlines():
        line=line.strip()
        if line.startswith('['): section=line.lower(); continue
        if section!='[events]': continue
        if line.lower().startswith('format:'):
            fields=[f.strip().lower() for f in line.split(':',1)[1].split(',')]; continue
        if not line.lower().startswith('dialogue:'): continue
        if not fields: fields=['layer','start','end','style','name','marginl','marginr','marginv','effect','text']
        values=line.split(':',1)[1].lstrip().split(',',len(fields)-1)
        if len(values)!=len(fields): continue
        entry=dict(zip(fields,values))
        def t(value):
            m=re.fullmatch(r'(\d+):(\d{2}):(\d{2})\.(\d{1,2})',value.strip())
            if not m: raise ValueError('Thời gian ASS không hợp lệ')
            h,mi,sec,cs=map(int,m.groups()); return ((h*60+mi)*60+sec)*1000+cs*(10 if len(m.group(4))==2 else 100)
        start,end=t(entry['start']),t(entry['end'])
        if end<=start: continue
        raw=entry.get('text','')
        pos=re.search(r'\\pos\((\d+),(\d+)\)',raw)
        move=re.search(r'\\move\(\d+,\d+,(\d+),(\d+)(?:,\d+,\d+)?\)',raw)
        x,y=(int(pos[1]),int(pos[2])) if pos else (int(move[1]),int(move[2])) if move else (960,970)
        cues.append(Cue(start,end,_ass_plain(raw),x,y, bool(re.search(r'\\[kK][fo]?\d+',raw)), entry.get('name', entry.get('actor','')).strip()))
    return cues


def read_subtitles(path: str | Path) -> list[Cue]:
    p=Path(path)
    text=p.read_text(encoding='utf-8-sig')
    ext=p.suffix.lower()
    readers={'.srt':parse_srt,'.vtt':parse_vtt,'.lrc':parse_lrc,'.ass':parse_ass,'.ssa':parse_ass}
    if ext not in readers: raise ValueError(f'Định dạng phụ đề chưa hỗ trợ: {ext}')
    return readers[ext](text)


def write_subtitles(cues: list[Cue], path: str | Path, **style) -> Path:
    p=Path(path); ext=p.suffix.lower()
    if ext=='.srt': return write_srt(cues,p)
    if ext=='.vtt': return write_vtt(cues,p)
    if ext=='.lrc': return write_lrc(cues,p)
    if ext in ('.ass','.ssa'): return write_ass(cues,p,**style)
    raise ValueError(f'Định dạng phụ đề chưa hỗ trợ: {ext}')


def _ass_color(value: str) -> str:
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',value): raise ValueError('Màu phải có dạng #RRGGBB')
    return ('&H00'+value[5:7]+value[3:5]+value[1:3]).upper()


def karaoke_word_durations(text: str, duration_ms: int) -> list[int]:
    """Distribute centiseconds using syllable/character weights (fallback, not forced alignment)."""
    tokens = re.findall(r'\S+', text)
    if not tokens:
        return []
    total = round(max(0, duration_ms) / 10)
    if total < len(tokens):
        return []  # Too short for one centisecond per word; render plain text.
    weights = [max(1.0, min(9.0, len(re.sub(r'[^\w]', '', t, flags=re.UNICODE)) ** 0.65)) for t in tokens]
    sum_w = sum(weights)
    # Largest-remainder distribution; sum must exactly match cue duration.
    remaining = total - len(tokens)
    raw = [remaining * w / sum_w for w in weights]
    result = [1 + int(x) for x in raw]
    fractions = sorted(range(len(tokens)), key=lambda i: raw[i] - int(raw[i]), reverse=True)
    for i in fractions[:total - sum(result)]:
        result[i] += 1
    return result


def _karaoke_text(text: str, duration_ms: int, effect: str = "step") -> str:
    """ASS karaoke with weighted fallback timings; exact sync requires word timestamps."""
    words = re.findall(r'\S+|\s+', text)
    spoken = [i for i,w in enumerate(words) if not w.isspace()]
    if not spoken:
        return _ass_escape(text)
    timings = karaoke_word_durations(text, duration_ms)
    if not timings:
        return _ass_escape(text)
    durations = dict(zip(spoken, timings))
    tag = {'step': r'\k', 'sweep': r'\kf', 'outline': r'\ko'}.get(effect, r'\k')
    return ''.join(('{'+tag+str(durations[i])+'}'+_ass_escape(w)) if i in durations else _ass_escape(w) for i,w in enumerate(words))


def write_ass(cues: list[Cue], path: str | Path, font_size: int = 54,
              color: str = '#FFFFFF', outline: int = 3, *, font_name: str = 'Arial',
              outline_color: str = '#000000', shadow: int = 1,
              karaoke: bool = False, highlight_color: str = '#FFD700', karaoke_effect: str = 'step', motion: str = 'none', motion_strength: int = 100, surface: str = 'none', surface_color: str = '#55CCFF', portrait: bool = False, portrait_auto_fit: bool = True, portrait_safe_preset: str = "social") -> Path:
    from .caption_motion import ass_motion, keyframes, ass_position, ass_cue_duration
    from .caption_surface import ass_surface
    surface_tags = ass_surface(surface, outline, shadow, surface_color)
    keyframes(motion, 0, motion_strength)
    if not 16 <= font_size <= 120: raise ValueError('Cỡ chữ phải từ 16 đến 120')
    if not 0 <= outline <= 10 or not 0 <= shadow <= 10: raise ValueError('Viền/bóng ngoài phạm vi 0-10')
    if any(ch in font_name for ch in ',\r\n'): raise ValueError('Tên font không hợp lệ')
    primary,secondary,stroke=map(_ass_color,(color,highlight_color,outline_color))
    header = ('[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n\n'
              '[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
              f'Style: Default,{font_name},{font_size},{primary},{secondary},{stroke},&H80000000,0,0,0,0,100,100,0,0,1,{outline},{shadow},2,20,20,20,1\n\n'
              '[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    if portrait: header=header.replace('PlayResX: 1920','PlayResX: 608')
    rows=[]
    for cue in cues:
        if not 0 <= cue.x <= 1920 or not 0 <= cue.y <= 1080: raise ValueError('Vị trí phụ đề vượt khung hình')
        columns = getattr(cue, 'columns', ())
        if columns:
            pitch = cue.pitch
            entries = [(text, round(cue.x + (i - (len(columns)-1)/2) * pitch), False)
                       for i, text in enumerate(columns)]
        else:
            entries = [(cue.text, cue.x, karaoke or cue.karaoke)]
        row_step = getattr(cue, 'row_step', 0) if columns else 0
        if row_step:
            # Explicit row centers allow spacing in ASS without changing glyph size.
            longest = max(len(col.split('\n')) for col in columns)
            align = getattr(cue, 'column_align', 'middle')
            expanded = []
            for text, column_x, _ in entries:
                words = text.split('\n')
                offset = -(longest-1)/2 if align == 'top' else (longest-1)/2-(len(words)-1) if align == 'bottom' else -(len(words)-1)/2
                expanded.extend((word, column_x, False, round(cue.y+(j+offset)*row_step)) for j,word in enumerate(words))
        else:
            expanded = [(text, x, k, None) for text,x,k in entries]
        for text, column_x, use_karaoke, explicit_y in expanded:
            column_y = cue.y
            align = getattr(cue, 'column_align', 'middle') if columns else 'middle'
            # Anchor the top/bottom of every column to the same estimated block edge.
            alignment = 5
            if align == 'top':
                alignment = 8
                column_y -= round(getattr(cue, 'column_height', 0) / 2)
            elif align == 'bottom':
                alignment = 2
                column_y += round(getattr(cue, 'column_height', 0) / 2)
            if explicit_y is not None:
                alignment, column_y = 5, explicit_y
            effective_size = font_size
            if portrait and not columns:
                from .portrait_caption import portrait_fit
                text, effective_size, _ = portrait_fit(text, dict(font_size=font_size, outline=outline, shadow=shadow,
                    motion=motion, motion_strength=motion_strength, surface=surface, portrait_auto_fit=portrait_auto_fit, portrait_safe_preset=portrait_safe_preset),
                    ass_cue_duration(cue.start_ms, cue.end_ms))
            duration = ass_cue_duration(cue.start_ms, cue.end_ms)
            caption=_karaoke_text(text,duration,karaoke_effect) if use_karaoke else _ass_escape(text)
            animation = ass_motion(motion, duration, motion_strength, shadow_alpha=48 if surface in ("neon", "depth", "halo") else 128)
            # ASS karaoke moves from secondary to primary; keep normal text as the base.
            karaoke_colors = (rf"\1c{secondary[:2]}{secondary[4:]}&\2c{primary[:2]}{primary[4:]}&"
                              if use_karaoke and karaoke_word_durations(text, duration) else "")
            position_x = round(column_x*608/1920) if portrait else column_x
            margin_l = margin_r = 0
            if portrait and not columns:
                from .portrait_caption import safe_horizontal_caption, safe_bounds
                position_x, column_y = safe_horizontal_caption(text, position_x, column_y, effective_size, outline, shadow, motion, motion_strength, duration, surface, portrait_safe_preset)
                # Per-dialogue margins leave vertical-column styles untouched.
                left, right, _, _ = safe_bounds(portrait_safe_preset)
                margin_l, margin_r = left, 608-right
            placement = ass_position(motion, duration, position_x, column_y, motion_strength)
            speaker = re.sub(r'[,\r\n]', ' ', getattr(cue, 'speaker', '') or '').strip()
            fitted = getattr(cue, 'fitted_font_size', 0)
            font_tag = rf'\fs{fitted}' if columns and 16 <= fitted <= 120 and fitted != font_size else ''
            if portrait and not columns and effective_size != font_size:
                font_tag = rf'\fs{effective_size}'
            rows.append(f'Dialogue: 0,{_ass_time(cue.start_ms, start=True)},{_ass_time(cue.end_ms)},Default,{speaker},{margin_l},{margin_r},0,,{{\\an{alignment}{placement}{font_tag}{surface_tags}{animation}{karaoke_colors}}}{caption}')
    target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(header+'\n'.join(rows)+'\n',encoding='utf-8-sig')
    return target

def ffmpeg_available() -> bool:
    return find_executable('ffmpeg') is not None

def _filter_path(path: Path) -> str:
    # FFmpeg filtergraph path escaping for Windows drive letters and separators.
    s = path.resolve().as_posix().replace('\\', '/')
    return s.replace(':', r'\:').replace("'", r"\'").replace('[', r'\[').replace(']', r'\]').replace(',', r'\,')

def render_video(video: str, output: str, *, subtitle_ass: str | None = None,
                 narration: str | None = None, audio_mode: str = 'replace',
                 burn_subtitles: bool = True, include_soft_subtitles: bool = False, stop_event=None,
                 original_volume: float = 1.0, narration_volume: float = 1.0, progress=None, encoder_args=None, limit_to_video=False, output_frame=None, frame_fit="contain", preview_seconds=None) -> str:
    """Render video using FFmpeg. replace: narration only; mix: original+narration.

    Subtitle output is explicitly opt-in: burn_subtitles burns ASS into pixels;
    include_soft_subtitles muxes a selectable track. Both false means NO subtitles.
    Existing subtitle streams are never copied from the source.
    """
    if not ffmpeg_available(): raise RuntimeError('Không tìm thấy FFmpeg trong PATH')
    video_path, out_path = Path(video), Path(output)
    # An unselected narration track is not an input or a source dependency.
    if audio_mode == 'original':
        narration = None
    if not video_path.is_file(): raise FileNotFoundError(video)
    if any(Path(v).resolve() == out_path.resolve() for v in (video, narration, subtitle_ass) if v): raise ValueError('Đầu ra phải khác video gốc và các track nguồn')
    if not ((subtitle_ass and (burn_subtitles or include_soft_subtitles)) or narration):
        raise ValueError('Cần chọn xuất phụ đề hoặc cung cấp audio thuyết minh')
    if burn_subtitles and include_soft_subtitles:
        raise ValueError('Không thể đồng thời ghi cứng và nhúng mềm phụ đề')
    if subtitle_ass and Path(subtitle_ass).stat().st_size < 50: raise ValueError('File phụ đề ASS trống hoặc không hợp lệ')
    if audio_mode not in ('replace', 'mix', 'original'): raise ValueError('Chế độ audio không hợp lệ')
    for label, level in [('original_volume', original_volume), ('narration_volume', narration_volume)]:
        if not 0 <= level <= 2: raise ValueError(f'{label} phải nằm trong khoảng 0–2')
    if narration and not Path(narration).is_file(): raise FileNotFoundError(narration)
    if subtitle_ass and not Path(subtitle_ass).is_file(): raise FileNotFoundError(subtitle_ass)
    if stop_event is not None and stop_event.is_set():
        raise TaskCancelled('Đã hủy xuất video')
    from .media_integrity import source_signature, source_unchanged, probe_video
    source_files = [(p,source_signature(p)) for p in (video,narration,subtitle_ass) if p]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    from .output_frame import portrait_filter
    framing = portrait_filter(output_frame, frame_fit)
    if preview_seconds is not None and not 0 < preview_seconds <= 20: raise ValueError("Thời lượng xem thử không hợp lệ")
    if preview_seconds is not None: limit_to_video=True
    needs_duration = progress is not None or limit_to_video
    # A mix already probes the source streams; reuse its container duration.
    mix_info = probe_video(video_path) if narration and audio_mode == 'mix' else None
    duration_ms = (_checked_duration_ms(mix_info['duration']) if mix_info is not None
                   else probe_media_duration_ms(str(video_path))) if needs_duration else 0
    if preview_seconds is not None: duration_ms=min(duration_ms,round(preview_seconds*1000))
    mix_audio = bool(mix_info and mix_info['audio_streams'])
    cmd = [require_executable('ffmpeg'), '-hide_banner', '-nostdin', '-y', '-progress', 'pipe:1', '-stats_period', '0.5', '-i', str(video_path)]
    encoding = list(encoder_args or ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20'])
    if framing or (subtitle_ass and burn_subtitles):
        from .resource_runtime import cpu_budget
        threads = cpu_budget(8)
        pool = str(min(4, threads))
        cmd[-2:-2] = ['-filter_threads', pool, '-filter_complex_threads', pool,
                      '-threads:v', pool]
        if any(codec in encoding for codec in ('libx264', 'libx265')) and not any(
                arg == '-threads' or arg.startswith('-threads:') for arg in encoding):
            encoding.extend(['-threads:v', str(threads)])
    if narration: cmd += ['-i', str(narration)]
    soft = bool(subtitle_ass and include_soft_subtitles)
    if soft: cmd += ['-i', str(subtitle_ass)]
    filters = [framing] if framing else []
    if subtitle_ass and burn_subtitles:
        filters.append(f"ass=filename='{_filter_path(Path(subtitle_ass))}'")
    if filters:
        cmd += ['-vf', ','.join(filters), *encoding]
        if framing: cmd += ['-pix_fmt','yuv420p']
    else:
        cmd += ['-c:v', 'copy']
    cmd += ['-map', '0:v:0']
    if mix_audio:
        mix_duration = 'longest' if limit_to_video else 'first'
        # normalize=0 preserves the user's independent volume levels.
        graph = (f'[0:a:0]volume={original_volume:.3f}[orig];'
                 f'[1:a:0]volume={narration_volume:.3f}[dub];'
                 f'[orig][dub]amix=inputs=2:duration={mix_duration}:dropout_transition=0:normalize=0[aout]')
        cmd += ['-filter_complex', graph, '-map', '[aout]', '-c:a', 'aac', '-b:a', '192k']
    elif narration and audio_mode in ('replace', 'mix'):
        cmd += ['-map', '1:a:0']
        if narration_volume != 1.0:
            cmd += ['-af', f'volume={narration_volume:.3f}']
        cmd += ['-c:a', 'aac', '-b:a', '192k']
    elif original_volume != 1.0:
        cmd += ['-map', '0:a:0?', '-af', f'volume={original_volume:.3f}', '-c:a', 'aac', '-b:a', '192k']
    else:
        cmd += ['-map', '0:a:0?', '-c:a', 'copy']
    if soft:
        cmd += ['-map', f'{2 if narration else 1}:s:0', '-c:s', 'mov_text']
    # Do not carry existing subtitle tracks into output; otherwise a player can
    # display the embedded track on top of the newly burned subtitle.
    else:
        cmd += ['-sn']
    if limit_to_video:
        cmd += ['-t', f'{duration_ms/1000:.3f}']
    # Write to a sibling temporary directory; publish only after verification.
    with tempfile.TemporaryDirectory(prefix='.vnvoice-render-', dir=out_path.parent) as folder:
        staged = Path(folder) / ('output' + out_path.suffix)
        cmd += ['-movflags', '+faststart', str(staged)]
        _run_render(cmd, out_path, duration_ms, stop_event, progress)
        from .media_integrity import validate_video
        evidence = validate_video(staged, audio_required=bool(narration and audio_mode in ('replace', 'mix')),
                       soft_subtitles=soft, expected_duration=duration_ms/1000 if limit_to_video else None)
        if framing and (evidence["width"],evidence["height"]) != tuple(output_frame): raise RuntimeError("Kích thước video đầu ra không đúng")
        if stop_event is not None and stop_event.is_set(): raise TaskCancelled('Đã hủy xuất video')
        if not all(source_unchanged(path, signature) for path,signature in source_files):
            raise RuntimeError('Nguồn đã thay đổi trong lúc xuất; giữ file đầu ra cũ')
        os.replace(staged, out_path)
    if progress is not None: progress(duration_ms, duration_ms, str(out_path))
    return str(out_path)


def _run_render(cmd, out_path, duration_ms, stop_event, progress):
    if stop_event is not None and stop_event.is_set():
        raise TaskCancelled('Đã hủy xuất video')
    # Read FFmpeg's machine-readable media timestamp, never an artificial timer.
    with tempfile.TemporaryFile(mode='w+t', encoding='utf-8', errors='replace') as log:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log,
                                text=True, encoding='utf-8', errors='replace', bufsize=1, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        import queue, threading
        events = queue.Queue()
        def read_progress():
            try:
                for line in (getattr(proc, 'stdout', None) or ()):
                    # FFmpeg emits many key/value fields per progress report.
                    # Only timestamps are consumed; drain everything else here.
                    if progress is not None and line.startswith('out_time='):
                        events.put(line)
            finally:
                events.put(None)
        reader = threading.Thread(target=read_progress, daemon=True)
        reader.start()
        try:
            if progress is not None:
                progress(0, duration_ms, str(out_path))
            while True:
                if stop_event is not None and stop_event.is_set():
                    proc.terminate()
                    try: proc.wait(timeout=5)
                    except subprocess.TimeoutExpired: proc.kill(); proc.wait()
                    raise TaskCancelled('Đã hủy xuất video')
                try: line = events.get(timeout=.15)
                except queue.Empty: continue
                if line is None: break
                if progress is not None and line.startswith('out_time='):
                    timestamp = line.partition('=')[2].strip()
                    try:
                        hh, mm, ss = timestamp.split(':')
                        current_ms = round((int(hh)*3600 + int(mm)*60 + float(ss))*1000)
                        progress(min(max(0,current_ms),max(0,duration_ms-1)), duration_ms, str(out_path))
                    except (ValueError, OverflowError):
                        pass
            if callable(getattr(proc, 'wait', None)):
                proc.wait()
            if stop_event is not None and stop_event.is_set():
                raise TaskCancelled('Đã hủy xuất video')
            if proc.returncode != 0:
                log.seek(0)
                raise RuntimeError('FFmpeg xuất video thất bại:\n' + log.read()[-2500:])
            return str(out_path)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            reader.join(timeout=1)
            pipe = getattr(proc, 'stdout', None)
            if hasattr(pipe, 'close'): pipe.close()


def inspect_subtitle_export(cues: list[Cue], *, source_has_hard_subtitles: bool = False) -> list[str]:
    """Return actionable warnings; hard subtitles cannot be detected from stream metadata."""
    warnings = []
    if source_has_hard_subtitles:
        warnings.append('Video nguồn đã có phụ đề cứng trên hình. Phụ đề mới sẽ chồng lên chữ cũ; hãy dùng nguồn sạch, xuất phụ đề mềm hoặc thay đổi vị trí.')
    ordered = sorted(enumerate(cues, 1), key=lambda item: (item[1].start_ms, item[1].end_ms))
    previous = None
    seen = set()
    for original_index, cue in ordered:
        if cue.end_ms <= cue.start_ms or cue.start_ms < 0:
            warnings.append(f'Dòng {original_index}: timecode không hợp lệ.')
        if cue.end_ms - cue.start_ms > 10000:
            warnings.append(f'Dòng {original_index}: kéo dài {(cue.end_ms-cue.start_ms)/1000:.2f}s; cần nghe lại và kiểm tra timecode.')
        if not cue.text.strip():
            warnings.append(f'Dòng {original_index}: phụ đề trống.')
        signature = (cue.start_ms, cue.end_ms, cue.text.strip().casefold())
        if signature in seen:
            warnings.append(f'Dòng {original_index}: trùng nội dung và timecode.')
        seen.add(signature)
        if previous and cue.start_ms < previous[1].end_ms:
            warnings.append(f'Dòng {previous[0]} và {original_index}: thời gian phụ đề chồng nhau.')
        if previous is None or cue.end_ms > previous[1].end_ms:
            previous = (original_index, cue)
    return warnings


def probe_media_duration_ms(path: str) -> int:
    """Read real container duration to avoid guessing from subtitle end time."""
    import json
    if not Path(path).is_file(): raise FileNotFoundError(path)
    result = subprocess.run([require_executable('ffprobe'), '-v', 'error', '-show_entries',
                             'format=duration', '-of', 'json', path],
                            check=True, capture_output=True, text=True, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return _checked_duration_ms(json.loads(result.stdout)['format']['duration'])


def _checked_duration_ms(value) -> int:
    duration = float(value)
    if not (0 < duration < 12 * 3600): raise ValueError('Thời lượng video không hợp lệ')
    return round(duration * 1000)
