"""Short, non-destructive benchmark of delogo and OpenCV inpainting on user's media."""
import argparse,json,subprocess,tempfile,time
from pathlib import Path
from .subtitle_removal import probe_source,preview_frame
from .runtime_diagnostics import require_executable

def benchmark(source,region,seconds=5):
    import cv2
    source=Path(source)
    info=probe_source(source);video=next(v for v in info['streams'] if v['codec_type']=='video')
    fw,fh=int(video['width']),int(video['height']);x,y,w,h=region
    if min(x,y)<0 or min(w,h)<2 or x+w>fw or y+h>fh:raise ValueError('Vùng chọn nằm ngoài video')
    duration=float(info.get('format',{}).get('duration') or 0)
    seconds=min(max(.5,float(seconds)),duration if duration>0 else 5)
    with tempfile.TemporaryDirectory(prefix='vnvoice_bench_') as td:
        td=Path(td)
        command=[require_executable('ffmpeg'),'-hide_banner','-loglevel','error','-nostdin','-y','-t',str(seconds),'-i',str(source),'-vf',f'delogo=x={x}:y={y}:w={w}:h={h}:show=0','-an','-c:v','libx264','-preset','medium','-crf','19',str(td/'delogo.mp4')]
        start=time.perf_counter();r=subprocess.run(command,capture_output=True,text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        delogo_elapsed=time.perf_counter()-start
        if r.returncode:raise RuntimeError(r.stderr[-1200:])
        # OpenCV speed is measured separately on decoded frames, excluding video encoding.
        cap=cv2.VideoCapture(str(source));mask=None;frames=0
        start=time.perf_counter()
        while frames<120 and (time.perf_counter()-start)<30:
            ok,frame=cap.read()
            if not ok:break
            if mask is None:
                import numpy as np
                mask=np.zeros(frame.shape[:2],dtype=np.uint8);mask[y:y+h,x:x+w]=255
            cv2.inpaint(frame,mask,3,cv2.INPAINT_TELEA);frames+=1
        elapsed=time.perf_counter()-start;cap.release()
    return {'sample_seconds':seconds,'delogo_seconds_including_decode_encode':round(delogo_elapsed,3),'delogo_realtime_factor':round(seconds/delogo_elapsed,2) if delogo_elapsed else None,'opencv_frames':frames,'opencv_fps_excluding_encode':round(frames/elapsed,2) if elapsed else None,'note':'OCR chưa được đo; OpenCV FPS không gồm mã hóa video. Không so sánh trực tiếp hai số.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('video');p.add_argument('--region',nargs=4,type=int,required=True,metavar=('X','Y','W','H'));p.add_argument('--seconds',type=float,default=5)
    a=p.parse_args();print(json.dumps(benchmark(a.video,a.region,a.seconds),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
