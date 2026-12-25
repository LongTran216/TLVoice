"""Optional real local Demucs smoke test; use a short clip containing vocals."""
import argparse
from pathlib import Path
import tempfile
import time
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from vnvoice.model_manager import app_root
from vnvoice.decoded_audio_cache import prepare_audio
from vnvoice.vocal_separation import separate_vocal


def main():
    parser=argparse.ArgumentParser(description='Test local Demucs with a short song clip.')
    parser.add_argument('source',help='Short audio/video clip containing vocals')
    args=parser.parse_args()
    root=app_root(); source=Path(args.source).resolve(strict=True)
    started=time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        reference=Path(tmp)/'reference.wav'; vocal=Path(tmp)/'vocal.wav'
        result=prepare_audio(source,reference)
        if (result or {}).get('recovered'): raise RuntimeError('Audio decode recovered errors; use another clip.')
        separate_vocal(source,reference,vocal,python=root/'tools'/'vocal_env'/'Scripts'/'python.exe',repo=root/'models'/'demucs',progress=lambda a,b,c: print(c,flush=True))
        print(f'PASS: real Demucs subprocess and PCM validation ({time.perf_counter()-started:.2f}s).')
        print('This does not measure lyric accuracy or vocal separation quality.')

if __name__=='__main__': main()
