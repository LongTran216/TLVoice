"""Explicit download for supported models."""
import argparse
import os
from pathlib import Path
from huggingface_hub import snapshot_download
ROOT=Path(__file__).resolve().parents[1]
MODELS={
 'whisper-small':('Systran/faster-whisper-small',ROOT/'models/whisper/small'),
 'whisper-medium':('Systran/faster-whisper-medium',ROOT/'models/whisper/medium'),
 'whisper-large-v3-turbo':('mobiuslabsgmbh/faster-whisper-large-v3-turbo',ROOT/'models/whisper/large-v3-turbo'),
}
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--model',choices=[*MODELS,'vieneu','sherpa','all'],default='all')
 parser.add_argument('--token',default=None,help='HF access token for gated models; prefer HF_TOKEN env var')
 args=parser.parse_args()
 selected=['whisper-small'] if args.model=='all' else ([] if args.model in ('vieneu','sherpa') else [args.model])
 if args.model in ('vieneu','all'):
  print('VieNeu weights: no verified single repository for this app version. Download using the VieNeu engine and verify actual synthesis before offline use.',flush=True)
 for name in selected:
  repo,dest=MODELS[name]
  dest.mkdir(parents=True,exist_ok=True)
  print(f'Downloading {name} -> {dest}',flush=True)
  snapshot_download(repo_id=repo,local_dir=str(dest),token=args.token)
  print(f'Completed {name}; download does not prove successful inference.',flush=True)
 if args.model in ('all','sherpa'):
  from vnvoice.sherpa_models import missing, install, require_models
  if missing(): install()
  print('Sherpa files ready:',require_models(),flush=True)
if __name__=='__main__':main()
