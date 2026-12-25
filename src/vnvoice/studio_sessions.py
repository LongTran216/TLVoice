"""Speaker-assigned dialogue and subtitle rendering.

Outputs are created in a dedicated project directory. Each utterance is resumable
through synthesize_long's content/voice keyed chunk cache. Timestamps are based
on rendered audio duration, not forced alignment.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from .atomic_storage import write_json
import json
import os
import re
from datetime import datetime
from hashlib import sha256
from .text_tools import parse_conversation, srt_stamp
from .audio_tools import audio_duration, transcode_audio
from .pipeline import synthesize_long, Cancelled

@dataclass(frozen=True)
class Turn:
    speaker: str
    text: str
    voice: str


def extract_turns(script: str, voice_map: dict[str, str], *, default_voice: str = '') -> list[Turn]:
    if not script.strip():
        raise ValueError('Chưa nhập lời thoại hoặc phụ đề.')
    lines = parse_conversation(script)
    if not lines:
        raise ValueError('Không có lời thoại hợp lệ.')
    missing = sorted({speaker for speaker, _ in lines if not voice_map.get(speaker, '').strip() and not default_voice.strip()})
    if missing:
        raise ValueError('Chưa gán giọng cho: ' + ', '.join(missing))
    return [Turn(speaker, text, voice_map.get(speaker, '').strip() or default_voice.strip()) for speaker, text in lines]


def subtitle_turns(text: str, voice: str) -> list[Turn]:
    """Plain transcript: one non-empty line is one caption, single chosen voice."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError('Chưa nhập transcript.')
    if not voice.strip():
        raise ValueError('Hãy chọn giọng đọc.')
    return [Turn('', line, voice) for line in lines]


def _write_json(path: Path, payload: dict):
    write_json(path, payload, indent=2, allow_nan=True)


def _identity(turns, chunk_size, cancel):
    from .db import get_voice
    from .narration_content_cache import reference_fingerprint,local_model_profile
    from .session_integrity import check
    from . import __version__
    voices=[]
    for voice in sorted({t.voice for t in turns}):
        check(cancel)
        record=get_voice(voice) if voice and voice!='__default__' else None
        ref=record['reference_path'] if record else ''
        voices.append((voice,str(ref),reference_fingerprint(ref,cancel) if ref else ''))
    settings=[__version__,local_model_profile(),voices,chunk_size]
    return sha256(json.dumps([settings,[(t.speaker,t.text,t.voice) for t in turns]],ensure_ascii=False).encode()).hexdigest()


def render_session(turns: list[Turn], output_dir: str, *, name: str = 'Hoi_thoai',
                   export_mp3: bool = False, create_srt: bool = True, chunk_size: int = 800,
                   progress=None, cancel=None, verify_transcript=False) -> dict:
    """Publish a checked session. Per-line receipts survive interrupted runs."""
    from .production_runtime import ProjectLock
    from .session_integrity import check
    from .cue_alignment import normalized
    turns=tuple(turns)
    if not turns or any(not t.text.strip() for t in turns):
        raise ValueError('Danh sách trống hoặc có dòng không có nội dung.')
    if not 500<=chunk_size<=900: raise ValueError('Đoạn TTS phải từ 500 đến 900 ký tự.')
    check(cancel)
    if verify_transcript:
        from .model_manager import inspect_model
        if not any(inspect_model(n)['ready'] for n in ('medium','large-v3-turbo','small')):
            raise RuntimeError('Kiểm chứng tiếng Việt cần Whisper Medium, Turbo hoặc Small.')
        if any(not normalized(t.text) for t in turns):
            raise ValueError('Có dòng chỉ chứa dấu câu, cần kiểm tra trước khi đối chứng.')
    safe_name=re.sub(r'[^\w\-]+','_',name,flags=re.UNICODE).strip('_')[:64] or 'Studio'
    identity=_identity(turns,chunk_size,cancel)
    project=Path(output_dir).expanduser() / f'{safe_name}_{identity[:16]}'
    project.mkdir(parents=True,exist_ok=True)
    lock=ProjectLock(project/'.session.lock')
    lock.acquire()
    try:
        return _render(turns,project,identity,name,chunk_size,create_srt,export_mp3,
                       verify_transcript,progress,cancel)
    finally:
        lock.release()


def _render(turns,project,identity,name,chunk_size,create_srt,export_mp3,verify,progress,cancel):
    from tempfile import TemporaryDirectory
    from .session_integrity import cached_pcm,check,inspect_pcm,merge_checked,publish,require_current
    from .voice_reference_quality import reference_signature
    import math
    n=len(turns)
    total=n*(2 if verify else 1)+2+int(export_mp3)
    def notify(i,label):
        if progress: progress(i,total,label)
    state=dict(name=name,total=n,completed=0,status='running',segments=[],reused=0,
               synthesized=0,identity=identity,review_rows=[],repeated_pcm=[])
    def save(path):
        state['created_or_updated']=datetime.now().isoformat(timespec='seconds')
        _write_json(path,state)
    progress_path=project/'session-progress.json'
    wavs=[]; stamps=[]; captions=[]; seen={}
    cursor=0
    try:
        save(progress_path)
        with TemporaryDirectory(prefix='.build-',dir=project) as tmp:
            stage=Path(tmp)
            for index,turn in enumerate(turns,1):
                check(cancel)
                wav=project/f'line_{index:05d}.wav'
                receipt=wav.with_suffix('.json')
                key=f'{identity}:{index}'
                cached=cached_pcm(wav,receipt,key,cancel)
                if cached is None:
                    new=stage/wav.name
                    synthesize_long(turn.text,str(new),voice='' if turn.voice=='__default__' else turn.voice,
                                    chunk_size=chunk_size,project_name=f'{identity[:16]}_{index}',
                                    verify_signal=True,cancel=cancel)
                    check(cancel)
                    try: info,_=inspect_pcm(new,cancel)
                    except ValueError as exc: raise ValueError(f'Câu {index}: {exc}') from exc
                    if cursor and info['rate']!=rate: raise ValueError(f'Câu {index} khác tần số lấy mẫu.')
                    os.replace(new,wav)
                    stamp=reference_signature(wav)
                    _write_json(receipt,dict(key=key,pcm=info))
                    state['synthesized']+=1
                else:
                    info,stamp=cached
                    state['reused']+=1
                if cursor and info['rate']!=rate: raise ValueError(f'Câu {index} khác tần số lấy mẫu.')
                rate=info['rate']
                start=cursor
                cursor+=info['frames']
                if round(cursor*1000/rate)<=round(start*1000/rate):
                    raise ValueError(f'Câu {index} quá ngắn để tạo mốc thời gian.')
                wavs.append(str(wav)); stamps.append(stamp)
                label=f'{turn.speaker}: {turn.text}' if turn.speaker else turn.text
                captions.append(f'{index}\n{srt_stamp(start/rate)} --> {srt_stamp(cursor/rate)}\n{label}\n')
                prior=seen.setdefault(info['pcm_sha256'],index)
                if prior!=index and turns[prior-1].text.strip()!=turn.text.strip():
                    state['repeated_pcm'].append([prior,index])
                state['segments'].append(dict(index=index,speaker=turn.speaker,voice=turn.voice,
                    text=turn.text,wav=str(wav),duration=info['frames']/rate,start_frame=start,end_frame=cursor,**info))
                state['completed']=index
                # Receipts are durable per line. Avoid serializing the growing
                # full chapter at every turn.
                if index & (index-1)==0 or index==n: save(progress_path)
                notify(index,f'Câu {index}/{n} · dùng lại {state["reused"]} · tạo {state["synthesized"]}')
            check(cancel)
            if identity!=_identity(turns,chunk_size,cancel):
                raise RuntimeError('Mẫu giọng hoặc model thay đổi. Hãy chạy lại.')
            require_current(wavs,stamps,cancel)
            files=[]
            if verify:
                from .speech_verification import review_chunks
                report=review_chunks([t.text for t in turns],wavs,cancel=cancel,
                    progress=lambda i,_,label:notify(n+i,label),checkpoint_dir=project)
                if len(report['chunks'])!=n: raise ValueError('Thiếu kết quả kiểm chứng.')
                state['review_rows']=[i for i,row in enumerate(report['chunks'],1) if row['review']]
                _write_json(stage/'transcript-review.json',report)
                files.append(stage/'transcript-review.json')
            check(cancel)
            merged=stage/'full.wav'
            state['audio']=merge_checked(wavs,state['segments'],merged,cancel)
            files.append(merged)
            notify(total-1-int(export_mp3),'Đã đối chiếu toàn bộ mẫu WAV')
            if create_srt:
                srt=stage/'captions.srt'
                srt.write_text('\n'.join(captions),encoding='utf-8-sig')
                files.append(srt)
            if export_mp3:
                check(cancel)
                mp3=stage/'full.mp3'
                transcode_audio(str(merged),str(mp3),cancel=cancel)
                actual=audio_duration(mp3)
                if not math.isfinite(actual) or actual<=0 or abs(actual-cursor/rate)>.25:
                    raise RuntimeError('MP3 lệch thời lượng so với WAV.')
                files.append(mp3)
                notify(total-1,'Đã kiểm tra thời lượng MP3')
            result=dict(folder=str(project),wav=str(project/'full.wav'),segments=wavs,
                        srt=str(project/'captions.srt') if create_srt else '',
                        mp3=str(project/'full.mp3') if export_mp3 else '',
                        transcript=str(project/'transcript-review.json') if verify else '',
                        reused=state['reused'],synthesized=state['synthesized'],
                        review_rows=state['review_rows'],repeated_pcm=state['repeated_pcm'],
                        duration=cursor/rate)
            state.update(status='completed',outputs=result)
            save(stage/'session.json')
            files.append(stage/'session.json')
            require_current(wavs,stamps,cancel)
            check(cancel)
            publish(files,project)
    except BaseException as exc:
        state['status']='paused' if isinstance(exc,(Cancelled,InterruptedError)) or (cancel is not None and cancel.is_set()) else 'failed'
        state['error']=str(exc)
        state.pop('outputs',None)
        save(progress_path)
        raise
    try: progress_path.unlink(missing_ok=True)
    except OSError: pass
    notify(total,'Hoàn thành audiobook')
    return result
