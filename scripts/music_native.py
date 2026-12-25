import argparse,json
from pathlib import Path
from vnvoice.native_music import DEFAULT_ROOT,install,verify
from vnvoice.music_long import generate
p=argparse.ArgumentParser();p.add_argument('root',type=Path,nargs='?',default=DEFAULT_ROOT);p.add_argument('--install',action='store_true');p.add_argument('--benchmark',action='store_true');p.add_argument('--duration',type=int,default=15);p.add_argument('--song',action='store_true');p.add_argument('--caption',default='');p.add_argument('--lyrics',default='');p.add_argument('--language',default='vi');p.add_argument('--bpm',type=int,default=90);p.add_argument('--seed',type=int,default=42);p.add_argument('--steps',type=int,default=8);p.add_argument('--profile',choices=('safe','balanced','fast'),default='safe');p.add_argument('--low-memory',action='store_true',help='Experimental: safe VAE only, minimum 4 GiB available, stop below 1 GiB');p.add_argument('--lyrics-file',type=Path);p.add_argument('--segment-limit',type=int,choices=(30,60,120,180),default=60);p.add_argument('--overlap',type=int,default=1);p.add_argument('--resume',type=Path);a=p.parse_args();a.lyrics=a.lyrics_file.read_text(encoding='utf-8-sig') if a.lyrics_file else a.lyrics
try:
    if a.benchmark:print(generate(a.root,Path('reports'),a.duration,a.song,a.caption,a.lyrics,language=a.language,bpm=a.bpm,seed=a.seed,steps=a.steps,profile=a.profile,low_memory=a.low_memory,segment_limit=a.segment_limit,overlap=a.overlap,resume=a.resume,progress=lambda d,t,msg:print(msg,flush=True)))
    else:
        def progress(done,total,msg):
            if done==total or done%(64*1024**2)<1024**2:print(msg,done,total,flush=True)
        report=install(a.root,progress=progress) if a.install else verify(a.root,deep=True)
        Path('reports').mkdir(exist_ok=True);Path('reports/music_native.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(0 if report['ready'] else 1)
except Exception as exc:p.exit(1,str(exc)+'\n')
