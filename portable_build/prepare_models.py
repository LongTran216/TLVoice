"""Download authorized HF models to an isolated cache, then validate. Run ONLINE on build PC."""
import argparse, os, sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True)
    p.add_argument('--whisper',default='small', choices=['tiny','base','small','medium','large-v3'])
    p.add_argument('--vieneu-repo',default='',help='Exact HF repo for the installed VieNeu SDK; optional if pre-cached')
    args=p.parse_args()
    root=Path(args.root).resolve(); root.mkdir(parents=True,exist_ok=True)
    os.environ['HF_HOME']=str(root/'hf_home')
    os.environ.pop('HF_HUB_OFFLINE',None)
    from huggingface_hub import snapshot_download
    repo='Systran/faster-whisper-'+args.whisper
    print('Whisper:',repo,flush=True)
    snapshot_download(repo_id=repo,local_dir=root/'whisper'/args.whisper)
    os.environ['VNVOICE_SHERPA_MODEL_DIR']=str(root/'sherpa_onnx')
    from vnvoice.sherpa_models import missing, install, require_models
    if missing(): install()
    print('Sherpa:',require_models(),flush=True)
    if args.vieneu_repo:
        print('VieNeu:',args.vieneu_repo,flush=True)
        snapshot_download(repo_id=args.vieneu_repo)  # Populate the actual HF cache used by SDK.
    else:
        print('VieNeu: no repo specified; SDK model cache must be prepared and tested separately.')
    print('Prepared model downloads. Runtime integration must be verified with offline smoke tests.')
if __name__=='__main__': main()
