"""Pure display helpers for the composer; no probing or background encoding."""
import math


def duration_text(seconds):
    try: n=max(0,int(float(seconds)))
    except (TypeError,ValueError,OverflowError): return '—'
    h,r=divmod(n,3600); m,s=divmod(r,60)
    return f'{h:02d}:{m:02d}:{s:02d}' if h else f'{m:02d}:{s:02d}'


def source_detail(d):
    return ' · '.join(str(v) for v in (duration_text(d['seconds']),d.get('codec'),d.get('format'),d.get('size')) if v)


def overview_text(info, options):
    cycle,audio=info['cycle_seconds'],info['audio_seconds']
    if options.loop: loop=f"{math.ceil(audio/cycle)} lượt (kể cả lượt cuối)"
    elif cycle+1/options.fps<audio: loop='Video ngắn hơn lời đọc — cần bật lặp hoặc thêm clip.'
    else: loop='Không lặp'
    codec={'h264':'H.264','hevc':'H.265','auto':'Tự chọn H.264 / H.265'}[options.codec]
    budget=info.get('target_budget')
    budget_line=(f"Mục tiêu {budget['target_mb']} MB · hình {budget['video_kbps']} kbps"+(' · ngân sách quá thấp' if not budget['feasible'] else '')+'\n') if budget else ''
    return (f"Hình: {duration_text(cycle)} · Lời đọc: {duration_text(audio)}\n"
            f"{loop}\n{options.width} × {options.height} · {options.fps} FPS{' (tự tối ưu)' if options.adaptive_fps else ''} · {codec} · CRF {options.crf}\n"
            f"AAC ≈ {info['size_audio_mb']:.1f} MB · PCM tạm ≈ {info['pcm_temp_mb']:.1f} MB\n"
            +budget_line+(f"Cân bằng lời đọc: {options.loudness_target} LUFS (giới hạn gain)\n" if options.normalize_chapters else "")+(f'Nhạc nền: {duration_text(info["music_details"]["seconds"])} · {options.music_volume:.0%}'+(' · tự giảm nhạc' if options.music_duck else '')+'\n' if info.get('music_details') else '')+'Dung lượng MP4: cần xuất mẫu để ước tính.')
