import argparse,json
from vnvoice.music_runtime import compatibility,benchmark,fetch_source
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('root',type=Path,nargs='?',default=Path('tools/ACE-Step-1.5'));p.add_argument('--fetch',action='store_true');p.add_argument('--benchmark',action='store_true');p.add_argument('--duration',type=int,choices=(15,30),default=15);p.add_argument('--song',action='store_true');a=p.parse_args()
try:
    if a.fetch: fetch_source(a.root)
    if a.benchmark: print(benchmark(a.root,Path('reports'),a.duration,a.song))
    else:
        report=compatibility(a.root);Path('reports').mkdir(exist_ok=True);Path('reports/music_compatibility.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(0 if report['compatible_metadata'] else 1)
except Exception as exc: p.exit(1,str(exc)+'\n')
