"""Read-only sampled-frame subtitle review. OCR is optional; no inference from missing OCR."""
from __future__ import annotations
import argparse, json, shutil, subprocess, tempfile, os
from pathlib import Path
from .smart_media_inspector import inspect_media

def discover_tesseract(explicit=None):
    """Locate and validate Tesseract without modifying the user's PATH."""
    candidates = [explicit, os.environ.get('VNVOICE_TESSERACT'), shutil.which('tesseract')]
    if os.name == 'nt':
        candidates += [str(Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Tesseract-OCR' / 'tesseract.exe'),
                       str(Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Tesseract-OCR' / 'tesseract.exe')]
    candidates += [str(Path(__file__).resolve().parents[2] / 'tools' / 'tesseract' / ('tesseract.exe' if os.name == 'nt' else 'tesseract'))]
    for candidate in candidates:
        if not candidate: continue
        try:
            result = subprocess.run([str(candidate), '--version'], capture_output=True, timeout=6, check=False, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode == 0: return str(candidate)
        except (OSError, subprocess.TimeoutExpired): pass
    return None

def ocr_diagnostics(explicit=None):
    binary = discover_tesseract(explicit)
    try:
        import pytesseract
        from PIL import Image
        python_ready = True
    except ImportError:
        python_ready = False
    languages = []
    if binary:
        try:
            result = subprocess.run([binary, '--list-langs'], capture_output=True, text=True, timeout=8, check=False, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode == 0: languages = [v.strip() for v in result.stdout.splitlines()[1:] if v.strip()]
        except (OSError, subprocess.TimeoutExpired): pass
    return {'python_ready':python_ready,'tesseract_path':binary,'languages':languages,'ready':bool(binary and python_ready)}

def sample_times(duration, count=6):
    if not 1 <= count <= 30: raise ValueError('samples must be between 1 and 30')
    if duration <= 0: return [0.0]
    return [round(duration * (i + 1) / (count + 1), 3) for i in range(count)]

def inspect_visual(source, *, output_dir=None, samples=6, ffmpeg=None, ffprobe=None, timeout=30, ocr=False, tesseract=None, ocr_lang="chi_sim+eng", allow_ocr_fallback=True, progress_callback=None):
    source=Path(source).expanduser().resolve()
    info=inspect_media(source, ffprobe=ffprobe, timeout=timeout)
    if not info['video_streams']: raise ValueError('Input has no video stream')
    engine=ffmpeg or shutil.which('ffmpeg')
    if not engine: raise RuntimeError('FFmpeg not found')
    if not 1 <= samples <= 30: raise ValueError('samples must be between 1 and 30')
    destination=Path(output_dir).expanduser().resolve() if output_dir else source.parent / (source.stem+'_visual_audit')
    destination.mkdir(parents=True, exist_ok=True)
    ocr_engine=None
    warnings=[]
    if ocr:
        diagnostics=ocr_diagnostics(tesseract)
        if diagnostics['ready']:
            import pytesseract
            from PIL import Image
            pytesseract.pytesseract.tesseract_cmd=diagnostics['tesseract_path']
            missing=[lang for lang in ocr_lang.split('+') if lang not in diagnostics['languages']]
            if missing:
                warnings.append('Missing OCR languages: '+', '.join(missing))
                if not allow_ocr_fallback: raise RuntimeError(warnings[-1])
            else: ocr_engine=(pytesseract, Image)
        else:
            warnings.append('OCR unavailable: check pytesseract, Pillow and tesseract.exe')
            if not allow_ocr_fallback: raise RuntimeError(warnings[-1])
    frames=[]
    for index, second in enumerate(sample_times(info['duration_seconds'], samples),1):
        image=destination / f'frame_{index:02d}.jpg'
        command=[str(engine),'-hide_banner','-loglevel','error','-nostdin','-ss',str(second),'-i',str(source),'-frames:v','1','-q:v','3','-y',str(image)]
        try: result=subprocess.run(command, capture_output=True, text=True, encoding='utf-8',errors='replace',timeout=timeout,check=False, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except subprocess.TimeoutExpired:
            frames.append({'time_seconds':second,'status':'error','error':'FFmpeg timeout'})
            if progress_callback: progress_callback(index,samples,second)
            continue
        if result.returncode or not image.is_file() or image.stat().st_size==0:
            frames.append({'time_seconds':second,'status':'error','error':result.stderr[-500:] or 'Frame extraction failed'});
            if progress_callback: progress_callback(index,samples,second)
            continue
        frame={'time_seconds':second,'status':'ok','image':str(image)}
        if ocr_engine:
            pytesseract, Image=ocr_engine
            try:
                with Image.open(image) as im:
                    width,height=im.size
                    crop=im.crop((0,int(height*.55),width,height))
                    text=pytesseract.image_to_string(crop,lang=ocr_lang,config='--psm 6',timeout=max(1,int(timeout))).strip()
                frame['ocr_text']=text[:1500]
            except Exception as exc: frame['ocr_error']=str(exc)[:300]
        frames.append(frame)
        if progress_callback: progress_callback(index, samples, second)
    report={'source':str(source),'metadata':info,'frames':frames,'ocr_enabled':bool(ocr_engine),'ocr_requested':bool(ocr),'ocr_languages':ocr_lang,'warnings':warnings,'hard_subtitles':'unknown','note':'Sampled frames and OCR text are evidence for manual review, not proof of hard subtitles.'}
    target=destination/'visual_report.json'
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=destination,suffix='.tmp',delete=False) as tmp:
        json.dump(report,tmp,ensure_ascii=False,indent=2); tmp_path=Path(tmp.name)
    tmp_path.replace(target)
    report['report_path']=str(target)
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description='VNVoice read-only visual subtitle inspector')
    p.add_argument('source',type=Path);p.add_argument('--output-dir',type=Path);p.add_argument('--samples',type=int,default=6)
    p.add_argument('--ocr',action='store_true');p.add_argument('--tesseract');p.add_argument('--ocr-lang',default='chi_sim+eng');p.add_argument('--strict-ocr',action='store_true');p.add_argument('--ffmpeg');p.add_argument('--ffprobe');p.add_argument('--timeout',type=float,default=30)
    a=p.parse_args(argv)
    try:
        print(json.dumps(inspect_visual(a.source,output_dir=a.output_dir,samples=a.samples,ocr=a.ocr,ffmpeg=a.ffmpeg,ffprobe=a.ffprobe,timeout=a.timeout,tesseract=a.tesseract,ocr_lang=a.ocr_lang,allow_ocr_fallback=not a.strict_ocr),ensure_ascii=False,indent=2));return 0
    except (OSError,RuntimeError,ValueError) as exc:
        p.exit(2,f'ERROR: {exc}\n')
if __name__=='__main__':raise SystemExit(main())
