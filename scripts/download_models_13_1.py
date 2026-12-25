"""Explicit model download, requires Internet; no WeSpeaker."""
import argparse
from pathlib import Path
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    'speechbrain': ('speechbrain/spkrec-ecapa-voxceleb', ROOT/'models/speechbrain/spkrec-ecapa-voxceleb'),
    'whisper-small': ('Systran/faster-whisper-small', ROOT/'models/whisper/small'),
    'whisper-medium': ('Systran/faster-whisper-medium', ROOT/'models/whisper/medium'),
    'whisper-large-v3-turbo': ('mobiuslabsgmbh/faster-whisper-large-v3-turbo', ROOT/'models/whisper/large-v3-turbo'),
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', choices=[*MODELS, 'vieneu', 'all'], default='speechbrain')
    args = parser.parse_args()
    selected = list(MODELS) if args.model == 'all' else ([] if args.model == 'vieneu' else [args.model])
    if args.model in ('vieneu','all'):
        print('VieNeu model: repository and weight layout depend on the installed vieneu version. No unverified repository is downloaded automatically.', flush=True)
        print('VieNeu weights are normally acquired by the installed VieNeu engine at first synthesis; internet may be required. Verify your configured model/cache before offline use.', flush=True)
    for key in selected:
        repo, destination = MODELS[key]
        destination.mkdir(parents=True, exist_ok=True)
        print(f'Downloading {key}: {repo} -> {destination}', flush=True)
        snapshot_download(repo_id=repo, local_dir=str(destination))
        print(f'Finished {key}', flush=True)

if __name__ == '__main__': main()
