"""Synthetic benchmark. Run from the VNVoice directory with PYTHONPATH=src."""
import json
import platform
import statistics
import time
from vnvoice.video_tools import Cue
from vnvoice.timeline_math import group_drag_delta, group_envelope
from vnvoice.character_memory import regions
import numpy as np


def baseline(cues, role, allowed=None):
    candidates=[]
    for i,c in enumerate(cues):
        if c.speaker != role or (allowed is not None and i not in allowed) or c.end_ms-c.start_ms<1800: continue
        if any(j!=i and d.speaker != role and d.start_ms<c.end_ms and d.end_ms>c.start_ms for j,d in enumerate(cues)): continue
        a=c.start_ms+100; b=c.end_ms-100
        if a<0: continue
        n=min(3000,b-a); a+=(b-a-n)//2
        if all(a>=q or a+n<=p for p,q in candidates): candidates.append((a,a+n))
    if len(candidates)>6: candidates=[candidates[i] for i in np.linspace(0,len(candidates)-1,6).astype(int)]
    return candidates


def measure(fn,*args):
    times=[]
    for _ in range(3):
        t=time.perf_counter()
        answer=fn(*args)
        times.append(1000*(time.perf_counter()-t))
    return answer,round(statistics.median(times),4)


def drag(xs):
    return [group_drag_delta(xs,0,i*20,20000000,100) for i in range(200)]


if __name__=='__main__':
    data=[]
    for n in (500,2000,5000):
        cues=[Cue(i*2400,i*2400+2000,'abc',speaker='AB'[i%2]) for i in range(n)]
        xs=[(c.start_ms,c.end_ms) for c in cues]
        for name,old,new in [('profile selection',(baseline,cues,'A'),(regions,cues,'A')),
                            ('200 group delta calculations',(drag,xs),(lambda x:drag(group_envelope(x)),xs))]:
            x,a=measure(*old)
            y,b=measure(*new)
            if x!=y:raise RuntimeError(name)
            data.append(dict(task=name,cues=n,rc1002_ms=a,rc1003_ms=b))
    print(json.dumps(dict(system=platform.system(),python=platform.python_version(),median_runs=3,results=data),indent=2))
