"""Sparse OCR search for subtitle-bearing moments. No claims about exhaustive detection."""
from pathlib import Path

def scan_subtitle_times(source, *, samples=12, language='chi_sim+eng'):
    import tempfile, cv2
    from .subtitle_removal import preview_frame, probe_source
    from .subtitle_locator import detect_frame
    info=probe_source(source)
    duration=float(info.get('format',{}).get('duration') or 0)
    if duration<=0:raise ValueError('Không xác định được thời lượng video')
    samples=max(2,min(int(samples),40))
    found=[]
    with tempfile.TemporaryDirectory(prefix='vnvoice_seek_') as td:
        for i in range(samples):
            t=min(max(0,duration-.15),duration*(i+.5)/samples)
            try:
                frame=cv2.imread(str(preview_frame(source,Path(td)/f'{i}.jpg',second=t)))
                if frame is None:continue
                result=detect_frame(frame,languages=language)
                if result.get('region') and result.get('confidence',0)>=35:
                    found.append({'second':round(t,2),'region':result['region'],'confidence':result['confidence']})
            except Exception:
                continue
    return {'duration':duration,'sampled':samples,'matches':found}
