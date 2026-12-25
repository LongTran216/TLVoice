"""Run the same clip on RC564 and RC565 (PYTHONPATH=src), compare JSON output.
Usage: python scripts/benchmark_rc565_ocr.py clip.mp4 --language eng
"""
import argparse,json,time
from vnvoice.video_ocr import extract_video_ocr
from vnvoice import __version__

def main():
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--language',default='eng');p.add_argument('--roi',type=float,nargs=4,default=[0,0,1,1]);p.add_argument('--runs',type=int,default=3);a=p.parse_args()
    results=[]
    for _ in range(max(1,a.runs)):
        t=time.perf_counter();r=extract_video_ocr(a.source,language=a.language,fractions=a.roi,profile='balanced');results.append(dict(seconds=round(time.perf_counter()-t,4),calls=r['calls'],samples=r['samples'],rows=r['rows']))
    print(json.dumps(dict(version=__version__,results=results),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
