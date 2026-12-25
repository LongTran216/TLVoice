"""Measure exact WAV hash bytes and checkpoint keys (no AI inference).
Run using PYTHONPATH=src python scripts/benchmark_rc1039_fingerprints.py.
For A/B set PYTHONPATH to the other source tree and run the same script.
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
import wave

import vnvoice
from vnvoice.asr_checkpoint import checkpoint_path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path)
    parser.add_argument('--repeats',type=int,default=12)
    args=parser.parse_args()
    if not 1 <= args.repeats <= 100:
        parser.error('repeats must be 1..100')
    with TemporaryDirectory() as d:
        root=Path(d); wav=root/'audio.wav'; model=root/'model.bin'
        model.write_bytes(b'test-model')
        with wave.open(str(wav),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            block=b'\x01\x00\x02\x00'*262144
            for _ in range(16): f.writeframesraw(block)
        size=wav.stat().st_size
        original=hashlib.sha256
        stats={'bytes':0,'full_hashes':0}
        class Counter:
            def __init__(self,*a,**kw):
                self.inner=original(*a,**kw); self.n=0
            def update(self,b):
                self.n+=len(b); stats['bytes']+=len(b); return self.inner.update(b)
            def hexdigest(self):
                if self.n==size: stats['full_hashes']+=1
                return self.inner.hexdigest()
            def __getattr__(self,k): return getattr(self.inner,k)
        # Temp model path and app version differ between processes, so compare only consistency
        # inside each run; the tests verify exact key identity for the same path.
        started=perf_counter()
        with patch('hashlib.sha256',Counter):
            keys=[str(checkpoint_path(root,wav,model,['benchmark',i%3])) for i in range(args.repeats)]
        elapsed=perf_counter()-started
        result={'version':vnvoice.__version__,'wav_bytes':size,'requests':args.repeats,
                'sha256_update_bytes':stats['bytes'],'full_wav_hashes':stats['full_hashes'],
                'elapsed_seconds':round(elapsed,6),'stable_keys':all(k==keys[i%3] for i,k in enumerate(keys)),
                'distinct_keys':len(set(keys))}
        print(json.dumps(result,indent=2))
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__': main()
