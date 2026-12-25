"""Read-only model readiness diagnostics; no downloads or secret printing."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    'speechbrain': ROOT/'models/speechbrain/spkrec-ecapa-voxceleb',
    'pyannote': ROOT/'models/pyannote/speaker-diarization-community-1',
    'whisper-small': ROOT/'models/whisper/small',
    'whisper-medium': ROOT/'models/whisper/medium',
    'whisper-large-v3-turbo': ROOT/'models/whisper/large-v3-turbo',
}

def pkg(name):
    try: return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError: return None

def check_subprocess(exe, code, timeout=50):
    if not Path(exe).is_file(): return {'ok':False,'reason':'python environment missing'}
    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
        cp=subprocess.run([str(exe),'-c',code],capture_output=True,text=True,timeout=timeout,creationflags=flags)
        return {'ok':cp.returncode==0,'reason':(cp.stderr or cp.stdout)[-500:] if cp.returncode else 'import OK'}
    except (OSError,subprocess.TimeoutExpired) as exc: return {'ok':False,'reason':str(exc)}

def model_state(name, path):
    if not path.is_dir(): return 'not_downloaded'
    files=[f for f in path.rglob('*') if f.is_file() and not f.name.endswith(('.lock','.tmp','.incomplete'))]
    if not files: return 'empty_directory'
    if name=='speechbrain':
        expected=['hyperparams.yaml']
    elif name=='pyannote':
        expected=['config.yaml']
    else: expected=['config.json']
    if not all(any(f.name==s for f in files) for s in expected): return 'incomplete_or_unrecognized'
    return 'files_present_unverified'

def collect():
    py=Path(sys.executable)
    models={k:{'path':str(v),'status':model_state(k,v)} for k,v in MODELS.items()}
    return {'python':sys.executable,'packages':{x:pkg(x) for x in ['speechbrain','torch','torchaudio','faster-whisper','stable-ts','vieneu']},
            'pyannote_shared':check_subprocess(py,'from pyannote.audio import Pipeline; import torch'),
            'models':models,'hf_token_configured':bool(os.environ.get('HF_TOKEN')),
            'inference_verified':False,
            'notes':['Model files and package imports do not establish actual inference readiness.',
                     'Do not share Hugging Face access tokens or put them in command-line arguments.']}

def main():
    a=argparse.ArgumentParser(); a.add_argument('--json',action='store_true'); a.add_argument('--strict',action='store_true'); args=a.parse_args()
    result=collect(); print(json.dumps(result,ensure_ascii=False,indent=2))
    if args.strict and (not result['packages']['speechbrain'] or result['models']['speechbrain']['status']!='files_present_unverified'):
        return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
