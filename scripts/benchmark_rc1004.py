"""Median CPU-side planning times, excluding models, Qt, and storage."""
import time,statistics,json,platform
from vnvoice.cue_risk import review_batch
from vnvoice.review_session import plan_session
from vnvoice.video_tools import Cue


def measure(count,legacy):
    cues=[Cue(i*2000,i*2000+1800,'xin chào') for i in range(count)]
    selected=set(range(count))
    samples=[]
    for _ in range(3):
        previous={}
        calls=0
        start=time.perf_counter()
        while len(previous)<count:
            plan=(review_batch if legacy else plan_session)(cues,[],count*2000,set(),previous,selected)
            if not plan['regions']:raise RuntimeError('stalled')
            previous.update({i:'match' for i,_,_ in plan['regions']})
            calls+=1
        samples.append(1000*(time.perf_counter()-start))
        assert set(previous)==selected
    return dict(planning_passes=calls,median_ms=round(statistics.median(samples),3))


if __name__=='__main__':
    print(json.dumps(dict(platform=platform.system(),python=platform.python_version(),
        planning_only=[dict(cues=n,rc1003=measure(n,True),rc1004=measure(n,False)) for n in (100,500,1000)]),indent=2))
