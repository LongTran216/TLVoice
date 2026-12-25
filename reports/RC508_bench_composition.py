"""Synthetic disjoint clip peak scan benchmark; excludes synthesis and disk I/O."""
import numpy as np
from time import perf_counter
from statistics import median

rate=24000
length=rate*600
clips=[(i*rate*20,np.full(rate*2,.75,dtype=np.float32)) for i in range(30)]
track=np.zeros(length,dtype=np.float32)

def run(new):
    track.fill(0)
    start=perf_counter(); peak=0.
    for pos,data in clips:
        track[pos:pos+len(data)]+=data
        if new: peak=max(peak,float(np.max(np.abs(data))))
    if not new:
        for pos in range(0,length,rate*10):
            peak=max(peak,float(np.max(np.abs(track[pos:pos+rate*10]))))
    assert peak==.75
    return perf_counter()-start

old=[];new=[]
for i in range(9):
    for mode in ([False,True] if i%2==0 else [True,False]):
        (new if mode else old).append(run(mode))
print(f'RC507 median {median(old)*1000:.3f} ms; RC508 median {median(new)*1000:.3f} ms')
print(f'Peak-scan frames avoided: {length}; clip frames: {sum(len(d) for _,d in clips)}')
