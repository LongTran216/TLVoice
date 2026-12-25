import argparse
import sys
from vnvoice.asr_setup import prepare_asr
from vnvoice.chinese_asr import MODELS, VERIFIERS
p=argparse.ArgumentParser();p.add_argument('--model',choices=(*VERIFIERS,'all'),default='all');p.add_argument('--offline',action='store_true');p.add_argument('--repair',action='store_true');p.add_argument('--import-root',help='Existing VNVoice folder or extracted model/archive folder');a=p.parse_args()
failed=[]
for name in MODELS if a.model=='all' else (a.model,):
    print(f'=== {name} ===',flush=True)
    def progress(n,t,s):
        print(f'\r{s}: {100*n/t:5.1f}% ({n/1048576:.1f}/{t/1048576:.1f} MiB)' if t else '\n'+s, end='' if t and n<t else '\n',flush=True)
    try:
        print(prepare_asr(name,allow_network=not a.offline,repair=a.repair,progress=progress,import_root=a.import_root))
    except Exception as exc:
        failed.append(name);print(f'\n{name}: {exc}',file=sys.stderr,flush=True)
if failed:
    print('Model thất bại: '+', '.join(failed),file=sys.stderr);sys.exit(1)
