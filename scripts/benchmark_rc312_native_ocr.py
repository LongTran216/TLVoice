"""Native FFmpeg + Tesseract fixture, run with PYTHONPATH=src python ... video.mkv.
Use --create to generate the deterministic test clip; no network or model downloads.
"""
import argparse,json,subprocess,time,statistics
from pathlib import Path

def create(path):
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.truetype('DejaVuSans.ttf',32)
    frames=[]
    for i in range(96):
        if 24<=i<48 or 72<=i<84:
            im=Image.new('L',(640,160),255)
            ImageDraw.Draw(im).text((50,55),'HELLO WORLD' if i<48 else 'SECOND LINE',font=font,fill=0)
        else:
            im=Image.new('L',(640,160),40+(i*7)%180)
        frames.append(im.tobytes())
    subprocess.run(['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','gray','-video_size','640x160','-framerate','12','-i','pipe:0','-c:v','ffv1',str(path)],input=b''.join(frames),check=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('video',type=Path);p.add_argument('--create',action='store_true');p.add_argument('--runs',type=int,default=3);a=p.parse_args()
    if a.create:create(a.video)
    from vnvoice.video_ocr import extract_video_ocr
    times=[]; outputs=[]
    for _ in range(a.runs):
        start=time.perf_counter(); out=extract_video_ocr(a.video, fractions=(0,0,1,1),profile='dynamic',language='eng',force_rescan=True)
        times.append(time.perf_counter()-start); outputs.append(out)
    assert all(x==outputs[0] for x in outputs)
    print(json.dumps({'median_seconds':statistics.median(times),'times':times,'result':outputs[0]},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
