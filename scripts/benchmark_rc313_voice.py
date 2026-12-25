"""Run with PYTHONPATH=src python scripts/benchmark_rc313_voice.py /path/to/RC312/VNVoice."""
import importlib.util
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time
import numpy as np
import soundfile as sf
from vnvoice import voice_sample_quality as new, voice_reference_quality as quality


def old_module(root,name):
    spec=importlib.util.spec_from_file_location('baseline_'+name,root/'src'/'vnvoice'/(name+'.py'))
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


def measure(fn, repetitions=3):
    runs=[]
    for _ in range(repetitions):
        t=time.perf_counter(); result=fn(); runs.append(time.perf_counter()-t)
    return statistics.median(runs),result


def main():
    root=Path(sys.argv[1]); old=old_module(root,'voice_sample_quality'); prior=old_module(root,'voice_reference_quality')
    rng=np.random.default_rng(313); rate=16000
    # Variable amplitude, finite non-clipping synthetic PCM, not real speech.
    x=(rng.uniform(-.08,.08,rate*180)*np.repeat(rng.uniform(.4,1,180),rate)).astype('float32')
    spans=[(0,len(x))]
    a,r=measure(lambda:old.select_context_samples(x,spans)); b,s=measure(lambda:new.select_context_samples(x,spans))
    assert len(r)==len(s) and all(np.array_equal(i,j) for i,j in zip(r,s))
    # Isolate pair ranking from signal scoring using the exact same candidates.
    candidates=[]
    for size in (8,12,20):
        for start in range(0,8000-size,4): candidates.append((start,start+size,float(rng.choice([.2,.4,.6,.8,1.]))))
    def exhaustive():
        best=None
        for p in candidates:
            for q in candidates:
                if p[1]>q[0]: continue
                rank=(min(p[2],q[2]),p[1]-p[0]+q[1]-q[0],p[2]+q[2],q[0]-p[1],-p[0])
                if best is None or rank>best[0]:best=rank,p,q
        return [(i[0],i[1]) for i in best[1:]]
    c,r=measure(exhaustive,1); d,s=measure(lambda:new._best_pair(candidates),3); assert r==s
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'audio.wav'; sf.write(p,x,rate,subtype='FLOAT')
        e,r=measure(lambda:prior.inspect_reference(p,signal_only=True),7); f,s=measure(lambda:quality.inspect_reference(p,signal_only=True),7); assert r==s
    print(json.dumps(dict(sample_seconds=180,selection_old=a,selection_new=b,pairs_candidates=len(candidates),ranking_old_single=c,ranking_new_median=d,signal_old=e,signal_new=f,output_parity=True),indent=2))

if __name__=='__main__': main()
