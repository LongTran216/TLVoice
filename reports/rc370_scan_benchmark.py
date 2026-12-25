"""Reproduce RC370 activity-mask microbenchmark (no real ASR)."""
import time
import statistics
import numpy as np
from vnvoice.music_subtitles import _nonzero_frame_runs


def old(x):
    out=[]
    for a in range(0,len(x),1600):
        b=min(len(x),a+1600)
        if np.any(x[a:b]):
            if out and out[-1][1]==a: out[-1]=(out[-1][0],b)
            else: out.append((a,b))
    return out


if __name__=='__main__':
    x=np.random.default_rng(370).normal(size=160000).astype(np.float32)
    x[32000:64000]=0
    assert old(x)==_nonzero_frame_runs(x)
    for fn in (old,_nonzero_frame_runs):
        ts=[]
        for _ in range(9):
            t=time.perf_counter()
            for i in range(200): fn(x)
            ts.append((time.perf_counter()-t)*1000/200)
        print(fn.__name__,statistics.median(ts))
