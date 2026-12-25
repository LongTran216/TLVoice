"""Native OCR/export benchmark on synthetic static subtitle video; optional old source A/B."""
import argparse, hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path


def run(source, destination):
    from vnvoice import balanced_subtitle_removal as m
    from vnvoice import __version__
    from vnvoice.media_integrity import probe_video
    original=m._ocr_boxes
    calls=[]; boxes=[]
    def counted(*args,**kwargs):
        result=original(*args,**kwargs); calls.append(1); boxes.extend(result); return result
    m._ocr_boxes=counted
    try:
        start=time.perf_counter()
        m.remove_balanced(source,destination,region=(0,90,320,90),languages='eng',sample_interval=.5,pro=True)
        elapsed=time.perf_counter()-start
    finally: m._ocr_boxes=original
    evidence=probe_video(destination)
    digest=subprocess.check_output(['ffmpeg','-v','error','-i',str(destination),'-map','0:v:0','-f','hash','-hash','sha256','-']).decode().strip()
    return dict(version=__version__,ocr_calls=len(calls),detected_boxes=len(boxes),seconds=round(elapsed,3),duration=evidence['duration'],frames=evidence['video_timing']['nb_frames'],audio_streams=evidence['audio_streams'],decoded_video_hash=digest)


def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline-src');p.add_argument('--worker',nargs=2);args=p.parse_args()
    if args.worker:
        print(json.dumps(run(*args.worker)));return
    with tempfile.TemporaryDirectory() as d:
        root=Path(d); source=root/'static.mkv'
        # FFV1 prevents source compression changes between repeated frames.
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=320x180:r=10:d=6','-vf','drawtext=text=HELLO WORLD:fontsize=26:fontcolor=white:borderw=2:x=45:y=130','-c:v','ffv1',str(source)],check=True)
        result={}
        src=Path(__file__).resolve().parents[1]/'src'
        for name,path in [('baseline',args.baseline_src),('current',src)]:
            if path is None: continue
            env=dict(os.environ,PYTHONPATH=str(path))
            raw=subprocess.check_output([sys.executable,__file__,'--worker',str(source),str(root/f'{name}.mkv')],env=env,text=True)
            result[name]=json.loads(raw.strip().splitlines()[-1])
        if 'baseline' in result:
            a,b=result['baseline'],result['current']; result['same_decoded_output']=a['decoded_video_hash']==b['decoded_video_hash'];result['ocr_calls_saved']=a['ocr_calls']-b['ocr_calls']
        print(json.dumps(result,indent=2))

if __name__=='__main__': main()
