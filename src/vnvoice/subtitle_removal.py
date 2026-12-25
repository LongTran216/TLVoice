"""Offline source-subtitle removal.

Soft subtitle streams can be removed losslessly. Burned-in subtitles cannot
be reconstructed losslessly; region repair is an explicit lossy approximation.
"""
from __future__ import annotations
import argparse
import json
import subprocess
from pathlib import Path
from .runtime_diagnostics import require_executable


def build_removal_command(source, destination, *, mode='soft', region=None):
    src, dst = Path(source), Path(destination)
    if not src.is_file():
        raise FileNotFoundError(src)
    if src.resolve() == dst.resolve():
        raise ValueError('Không được ghi đè video nguồn')
    if dst.suffix.lower() not in ('.mp4', '.mkv', '.mov'):
        raise ValueError('Đầu ra phải là MP4, MKV hoặc MOV')
    if mode not in ('soft', 'region', 'temporal', 'adaptive'):
        raise ValueError('Chế độ không hợp lệ')
    cmd = [require_executable('ffmpeg'), '-hide_banner', '-nostdin', '-y', '-i', str(src),
           '-map', '0:v:0', '-map', '0:a?', '-map_metadata', '0', '-sn', '-dn']
    if mode == 'soft':
        cmd += ['-c', 'copy']
    else:
        if region is None or len(region) != 4:
            raise ValueError('Cần vùng xóa (x, y, width, height)')
        if any(not isinstance(v, int) or isinstance(v, bool) for v in region):
            raise ValueError('Vùng xóa phải là số nguyên')
        x, y, w, h = region
        if min(x, y) < 0 or min(w, h) < 2 or w > 8192 or h > 8192:
            raise ValueError('Vùng xóa không hợp lệ')
        # Temporal median is experimental, not guaranteed to remove persistent text.
        # Only process the selected crop; avoid a full-frame temporal filter.
        vf = (f'split=2[base][work];[work]crop={w}:{h}:{x}:{y},'
              f'tmedian=radius=3:planes=15[patch];[base][patch]'
              f'overlay={x}:{y}:shortest=1') if mode == 'temporal' else (
              f'delogo=x={x}:y={y}:w={w}:h={h}:show=0')
        cmd += ['-vf', vf,
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-c:a', 'copy']
    cmd += ['-map_chapters', '0', '-max_muxing_queue_size', '2048', str(dst)]
    return cmd


def remove_subtitles(source, destination, *, mode='soft', region=None, timeout=None):
    import os, uuid
    dst = Path(destination)
    cmd = build_removal_command(source, destination, mode=mode, region=region)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f'.{dst.stem}.{uuid.uuid4().hex}.partial{dst.suffix}')
    cmd[-1] = str(tmp)
    cmd[1:1] = ['-loglevel', 'error']
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        from .media_decode_diagnostics import reject_incomplete_source
        reject_incomplete_source(result.stderr)
        if result.returncode != 0:
            raise RuntimeError('FFmpeg thất bại: ' + result.stderr[-1800:])
        if not tmp.is_file() or tmp.stat().st_size == 0:
            raise RuntimeError('FFmpeg không tạo được đầu ra hợp lệ')
        os.replace(tmp, dst)
        return dst
    finally:
        tmp.unlink(missing_ok=True)



def probe_source(source):
    """Inspect streams and video dimensions; no OCR inference is claimed."""
    result = subprocess.run([require_executable('ffprobe'), '-v', 'error', '-show_entries',
        'format=duration:stream=index,codec_type,codec_name,width,height,pix_fmt,bit_rate,color_space,color_transfer,color_primaries,color_range:stream_tags=rotate:stream_side_data=rotation',
        '-of', 'json', str(source)], capture_output=True, text=True, timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError('Không thể đọc thông tin video: ' + result.stderr[-600:])
    return json.loads(result.stdout)


def remove_subtitles_safe(source, destination, *, mode='soft', region=None,
                          progress=None, cancel=None, encoding="auto", regions=None, expected_source=None, _source_info=None):
    """Stream-safe FFmpeg job with responsive cancellation and atomic publish.

    The video is processed with FFmpeg only. Hard-subtitle removal is a lossy
    delogo operation, not AI reconstruction.
    """
    import os
    import queue
    import threading
    import time
    import uuid
    import tempfile
    from .task_runtime import TaskCancelled
    from .media_integrity import source_signature, source_unchanged
    src, dst = Path(source), Path(destination)
    if src.resolve() == dst.resolve():
        raise ValueError('Không được ghi đè video nguồn')
    if cancel is not None and cancel.is_set():
        raise TaskCancelled('Đã hủy xử lý video')
    if regions is not None and not regions:
        raise ValueError('Cần ít nhất một vùng xử lý')
    signature = source_signature(src)
    if expected_source is not None and signature != expected_source:
        raise RuntimeError('Video nguồn đã thay đổi trong lúc chờ. Hãy kiểm tra lại vùng xóa.')
    if mode == 'adaptive' and regions is None:
        decision = assess_temporal_suitability(src, region, cancel=cancel)
        mode = decision['mode']
        if progress:
            progress(0, 100, 'Tự chọn ' + ('Temporal' if mode == 'temporal' else 'FFmpeg delogo') + ': ' + decision['reason'])
    info = _source_info if _source_info is not None and expected_source == signature else probe_source(src)
    cmd = build_removal_command(src, dst, mode='region' if regions is not None else mode, region=regions[0][:4] if regions else region)
    source_streams = info.get('streams', [])
    video = next((v for v in source_streams if v.get('codec_type') == 'video'), None)
    if video is None:
        raise ValueError('Nguồn không có luồng video')
    if regions is not None:
        from .timed_regions import region_filter
        cmd[cmd.index('-vf')+1] = region_filter(regions, video['width'], video['height'], float(info.get('format',{}).get('duration') or 0))
        mode = 'region'
        # Sample-based encoding seeks reset timestamps; use a fixed quality profile.
        if encoding == 'auto': encoding = 'balanced'
    elif mode in ('region', 'temporal', 'adaptive'):
        x, y, w, h = region
        if x+w > int(video.get('width') or 0) or y+h > int(video.get('height') or 0):
            raise ValueError('Vùng xóa vượt quá kích thước khung hình')
    if cancel is not None and cancel.is_set():
        raise TaskCancelled('Đã hủy xử lý video')
    duration = float(info.get('format', {}).get('duration') or 0)
    if mode != 'soft':
        from .smart_video_encoder import choose_encoding
        start = cmd.index('-c:v')
        end = cmd.index('-c:a')
        try:
            cmd[start:end] = choose_encoding(src, cmd[cmd.index('-vf')+1], encoding, cancel, progress, source_info=info)
        except InterruptedError as exc:
            raise TaskCancelled(str(exc)) from exc
        if dst.suffix.lower() in ('.mp4', '.mov'):
            if 'libx265' in cmd: cmd[-1:-1] = ['-tag:v','hvc1']
            cmd[-1:-1] = ['-movflags','+faststart']
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name('.' + dst.stem + '.' + uuid.uuid4().hex + '.partial' + dst.suffix)
    cmd[-1] = str(tmp)
    cmd[1:1] = ['-loglevel', 'error', '-progress', 'pipe:1', '-nostats', '-stats_period', '0.25']
    process = None
    reader = None
    error_file = tempfile.TemporaryFile(mode='w+b')
    events = queue.Queue()
    def read_progress(pipe):
        try:
            for line in pipe:
                events.put(line)
        finally:
            events.put(None)
    filter_path = None
    try:
        if regions is not None:
            # File-backed graph avoids Windows CreateProcess command-length limit.
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.ffgraph', delete=False) as graph:
                filter_path = Path(graph.name)
                idx = cmd.index('-vf')
                graph.write(cmd[idx+1])
            cmd[idx:idx+2] = ['-/filter:v', str(filter_path)]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=error_file,
                                   text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        reader = threading.Thread(target=read_progress, args=(process.stdout,), daemon=True)
        reader.start()
        last = 0
        finished = False
        while not finished:
            if cancel is not None and cancel.is_set():
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                raise TaskCancelled('Đã hủy xử lý video')
            try:
                line = events.get(timeout=0.15)
            except queue.Empty:
                if process.poll() is not None and not reader.is_alive():
                    break
                continue
            if line is None:
                finished = True
                continue
            if line.startswith('out_time=') and duration > 0:
                try:
                    hh, mm, ss = line.split('=', 1)[1].strip().split(':')
                    current = float(hh)*3600 + float(mm)*60 + float(ss)
                    pct = min(99, max(last, int(current / duration * 100)))
                    if pct > last and progress:
                        progress(pct, 100, 'Đang xóa phụ đề')
                    last = pct
                except (ValueError, OverflowError):
                    pass
        rc = process.wait()
        if cancel is not None and cancel.is_set():
            raise TaskCancelled('Đã hủy xử lý video')
        if rc != 0 or not tmp.exists() or tmp.stat().st_size == 0:
            error_file.seek(0)
            details = error_file.read()[-2500:].decode('utf-8','replace').strip()
            raise RuntimeError(f'FFmpeg xuất video thất bại (mã {rc}): {details or "không có thông tin lỗi"}')
        from .media_decode_diagnostics import inspect_log, reject_incomplete_source
        reject_incomplete_source(inspect_log(error_file))
        output = probe_source(tmp)
        streams = output.get('streams', [])
        output_video = next((v for v in streams if v.get('codec_type')=='video'),None)
        if output_video is None:
            raise RuntimeError('Đầu ra thiếu luồng video')
        src_size = (video.get('width'), video.get('height'))
        dst_size = (output_video.get('width'), output_video.get('height'))
        if all(src_size) and all(dst_size) and src_size!=dst_size:
            rotations=[item.get('rotation',0) for item in video.get('side_data_list',[])]
            rotations.append(video.get('tags',{}).get('rotate',0))
            if not (dst_size==src_size[::-1] and any(abs(float(r))%180==90 for r in rotations)):
                raise RuntimeError('Kích thước hình ảnh đầu ra không khớp nguồn')
        if any(v.get('codec_type') == 'subtitle' for v in streams):
            raise RuntimeError('Đầu ra vẫn có phụ đề mềm')
        input_audio = sum(v.get('codec_type') == 'audio' for v in source_streams)
        output_audio = sum(v.get('codec_type') == 'audio' for v in streams)
        if input_audio != output_audio:
            raise RuntimeError(f'Số luồng âm thanh không khớp ({input_audio} → {output_audio})')
        if duration > 0:
            output_duration = float(output.get('format', {}).get('duration') or 0)
            if output_duration <= 0 or abs(output_duration-duration) > max(1.5, duration*0.01):
                raise RuntimeError('Thời lượng video đầu ra không hợp lệ')
        if cancel is not None and cancel.is_set():
            raise TaskCancelled('Đã hủy xử lý video')
        if not source_unchanged(src, signature):
            raise RuntimeError('Video nguồn đã thay đổi trong lúc xử lý; giữ file đầu ra cũ.')
        os.replace(tmp, dst)
        if progress:
            progress(100, 100, 'Hoàn thành')
        return dst
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait()
        if process is not None and process.stdout:
            process.stdout.close()
        if reader is not None:
            reader.join(timeout=1)
        error_file.close()
        if filter_path is not None:
            filter_path.unlink(missing_ok=True)
        if tmp.exists():
            tmp.unlink()


def preview_frame(source, destination, *, second=1):
    """Extract a representative frame for region selection."""
    if not Path(source).is_file(): raise FileNotFoundError(source)
    result = subprocess.run([require_executable('ffmpeg'), '-hide_banner', '-loglevel', 'error',
        '-nostdin', '-y', '-ss', str(max(0, float(second))), '-i', str(source),
        '-frames:v', '1', str(destination)], capture_output=True, text=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode or not Path(destination).is_file():
        raise RuntimeError('Không lấy được ảnh xem trước: ' + result.stderr[-500:])
    return Path(destination)

def main(argv=None):
    p = argparse.ArgumentParser(description='VNVoice: xóa phụ đề mềm hoặc xử lý vùng phụ đề cứng')
    p.add_argument('source')
    p.add_argument('output')
    p.add_argument('--mode', choices=['soft', 'region'], default='soft')
    p.add_argument('--region', nargs=4, type=int, metavar=('X','Y','W','H'))
    args = p.parse_args(argv)
    print(remove_subtitles(args.source, args.output, mode=args.mode, region=args.region))

if __name__ == '__main__':
    main()


def remove_auto_balanced(source, destination, *, region=None, progress=None, cancel=None, encoding="auto", expected_source=None):
    """No OCR/OpenCV. Copy when a subtitle stream exists, otherwise delogo a user-selected region."""
    from .media_integrity import source_signature
    from .task_runtime import TaskCancelled
    if cancel is not None and cancel.is_set():
        raise TaskCancelled('Đã hủy xử lý video')
    signature = source_signature(source)
    if expected_source is not None and signature != expected_source:
        raise RuntimeError('Video nguồn đã thay đổi trong lúc chờ. Hãy kiểm tra lại vùng xóa.')
    info=probe_source(source)
    has_soft=any(stream.get('codec_type')=='subtitle' for stream in info.get('streams',[]))
    if not has_soft and region is None:
        raise ValueError('Phụ đề cứng: hãy chọn vùng cần xóa trên khung hình')
    return remove_subtitles_safe(source,destination,mode='soft' if has_soft else 'region',
                                 region=None if has_soft else region,progress=progress,cancel=cancel,encoding=encoding,expected_source=signature,_source_info=info)


def preview_ffmpeg_comparison(source, *, second=1, region=None, mode='region', regions=None, expected_source=None):
    """Return two PNG byte strings; uses FFmpeg only, without OpenCV/Pillow."""
    from .media_integrity import source_unchanged
    def check_source():
        if expected_source is not None and not source_unchanged(source,expected_source):
            raise RuntimeError('Video nguồn đã thay đổi. Hãy xem thử lại.')
    check_source()
    if regions is not None:
        region = regions[0][:4]
        mode = 'region'
    if mode == 'auto':
        mode = analyze_subtitle_source(source)['recommended_mode']
    if mode == 'soft':
        result = subprocess.run([require_executable('ffmpeg'), '-v', 'error', '-ss', str(second), '-i', str(source), '-map', '0:v:0', '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', 'pipe:1'], capture_output=True, timeout=90, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode or not result.stdout:
            raise RuntimeError('Không thể xem thử video.')
        check_source()
        return result.stdout, result.stdout
    if region is None or len(region)!=4:
        raise ValueError('Cần vùng xóa để xem thử')
    info=probe_source(source)
    video=next((s for s in info.get('streams',[]) if s.get('codec_type')=='video'),None)
    if video is None: raise ValueError('Video không có luồng hình ảnh')
    x,y,w,h=region
    if min(x,y)<0 or min(w,h)<2 or x+w>int(video.get('width') or 0) or y+h>int(video.get('height') or 0):
        raise ValueError('Vùng xem thử nằm ngoài video')
    if mode not in ('region', 'temporal', 'adaptive', 'soft'):
        raise ValueError('Chế độ xem thử không hợp lệ')
    if mode == 'adaptive':
        mode = assess_temporal_suitability(source, region)['mode']
    # Seek before decoding a short window so temporal mode has neighboring frames.
    start=max(0,float(second)-1.0)
    base=[require_executable('ffmpeg'),'-hide_banner','-loglevel','error','-nostdin',
          '-ss',str(start),'-i',str(source)]
    vf=(f'split=2[base][work];[work]crop={w}:{h}:{x}:{y},'
        f'tmedian=radius=3:planes=15[patch];[base][patch]overlay={x}:{y}:shortest=1') if mode=='temporal' else (
        f'delogo=x={x}:y={y}:w={w}:h={h}:show=0')
    if regions is not None:
        from .timed_regions import region_filter
        vf = region_filter(regions, video['width'], video['height'], float(info.get('format',{}).get('duration') or 0), offset=start)
    output=[]
    for filter_expr in (None,vf):
        check_source()
        cmd=base+(['-vf',filter_expr] if filter_expr else [])+['-ss',str(float(second)-start),
              '-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1']
        import tempfile
        with tempfile.TemporaryDirectory(prefix='vnvoice_preview_graph_') as td:
            if regions is not None and filter_expr:
                graph=Path(td)/'preview.ffgraph'
                graph.write_text(filter_expr, encoding='utf-8')
                idx=cmd.index('-vf')
                cmd[idx:idx+2]=['-/filter:v',str(graph)]
            result=subprocess.run(cmd,capture_output=True,timeout=90,creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or not result.stdout:
            raise RuntimeError('Không thể xem thử FFmpeg: '+result.stderr.decode(errors='replace')[-500:])
        check_source()
        output.append(result.stdout)
    return tuple(output)


def analyze_subtitle_source(source):
    """Fast, deterministic stream assessment without OCR or video decoding.

    A video stream cannot tell whether text is burned in; never claim detection.
    """
    info = probe_source(source)
    streams = info.get('streams', [])
    videos = [s for s in streams if s.get('codec_type') == 'video']
    if not videos:
        raise ValueError('Không tìm thấy luồng video')
    subs = [s for s in streams if s.get('codec_type') == 'subtitle']
    video = videos[0]
    return {
        'width': int(video.get('width') or 0),
        'height': int(video.get('height') or 0),
        'duration': float(info.get('format', {}).get('duration') or 0),
        'subtitle_stream_count': len(subs),
        'subtitle_codecs': [s.get('codec_name', 'unknown') for s in subs],
        'audio_stream_count': sum(s.get('codec_type') == 'audio' for s in streams),
        'recommended_mode': 'soft' if subs else 'region',
        'warning': ('Có phụ đề mềm; nếu video còn chữ in cứng, hãy chọn chế độ Vùng thủ công.'
                    if subs else 'Không phát hiện phụ đề mềm; không thể xác định chữ in cứng chỉ từ metadata.'),
    }


def assess_temporal_suitability(source, region, *, cancel=None, sample_count=5):
    """Conservative FFmpeg-only sampling gate (no OCR/OpenCV).

    The gate is a heuristic, NOT a guarantee of text removal. Prefer delogo
    whenever evidence of changing background is insufficient or ambiguous.
    """
    import numpy as np
    if cancel is not None and cancel.is_set():
        raise RuntimeError('Đã hủy xử lý video')
    info = probe_source(source)
    video = next((s for s in info.get('streams', []) if s.get('codec_type') == 'video'), None)
    if not video:
        raise ValueError('Nguồn không có luồng video')
    if region is None or len(region) != 4 or any(type(v) is not int for v in region):
        raise ValueError('Cần vùng xóa hợp lệ')
    x, y, w, h = region
    if min(x,y)<0 or min(w,h)<2 or x+w>int(video.get('width') or 0) or y+h>int(video.get('height') or 0):
        raise ValueError('Vùng xóa vượt quá video')
    duration = float(info.get('format', {}).get('duration') or 0)
    fallback = {'mode':'region','reason':'Không đủ dữ liệu chuyển động tin cậy; dùng delogo'}
    if duration < 3:
        return {**fallback,'reason':'Video quá ngắn để đánh giá Temporal'}
    # Sample close frames around one instant; bounded to <= 320px patch.
    scale = min(1.0, 320/max(w,h))
    sw, sh = max(2,int(w*scale)), max(2,int(h*scale))
    middle = min(duration-1, max(1, duration/2))
    frames=[]
    for offset in (-0.6,-0.3,0,0.3,0.6)[:max(3,min(5,sample_count))]:
        if cancel is not None and cancel.is_set():
            raise RuntimeError('Đã hủy xử lý video')
        t = max(0,middle+offset)
        cmd=[require_executable('ffmpeg'),'-v','error','-nostdin','-ss',str(t),'-i',str(source),
             '-vf',f'crop={w}:{h}:{x}:{y},scale={sw}:{sh},format=gray',
             '-frames:v','1','-f','rawvideo','-pix_fmt','gray','pipe:1']
        try:
            res=subprocess.run(cmd,capture_output=True,timeout=25,creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError,subprocess.TimeoutExpired):
            return fallback
        if res.returncode or len(res.stdout)!=sw*sh:
            return fallback
        frames.append(np.frombuffer(res.stdout,dtype=np.uint8).reshape(sh,sw).astype(np.int16))
    cube=np.stack(frames)
    variation=np.median(np.max(cube,axis=0)-np.min(cube,axis=0))
    # Temporal median is most plausible for modest, widespread motion.
    # High variation indicates scene changes/fast motion: avoid ghosting.
    if 9 <= variation <= 24:
        return {'mode':'temporal','reason':f'Biến thiên khung hình mức vừa ({variation:.1f}); Temporal thử nghiệm'}
    return {**fallback,'reason':f'Biến thiên {variation:.1f} không phù hợp Temporal; dùng delogo'}
