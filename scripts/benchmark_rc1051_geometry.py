"""A/B using actual legacy gap recovery and synthetic PCM; no neural inference."""
import hashlib, json, statistics, tempfile, time, wave
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice.asr_recovery import recover_gaps
from vnvoice.speech_first import union


def main():
    # 10000 disjoint cues in 100 occupied blocks, with 1s gaps between blocks.
    cues=[S(start=2*i+j*.009,end=2*i+j*.009+.004,text='old') for i in range(100) for j in range(100)]
    spans=[(int((2*i+1)*16000),int((2*i+2)*16000)) for i in range(100)]
    class Model:
        def __init__(self): self.calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            return iter([S(start=0.,end=len(x)/16000,text='xin chào',words=[],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)]),None
    times=[]; digests=[]; reports=[]
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'input.wav'
        with wave.open(str(wav),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''))
            for _ in range(200): f.writeframesraw(b'\x00\x20'*16000)
        for _ in range(5):
            m=Model(); report={}; start=time.perf_counter()
            out=recover_gaps(m,wav,cues,'vi',200,{'beam_size':4},speech_spans=spans,fraction=2,max_candidates=100,report=report)
            times.append(time.perf_counter()-start)
            digests.append(hashlib.sha256(json.dumps([(r.start,r.end,r.text) for r in out]).encode()).hexdigest())
            reports.append((m.calls,len(out)-len(cues),report['planned'],report['deferred'],report['unresolved']))
    assert len(set(digests))==len(set(reports))==1
    # Isolated query work; compare against linear reference from old recovery.
    intervals=[(i*3,i*3+1) for i in range(50000)]
    targets=[(i*75+1,i*75+4) for i in range(2000)]
    try:
        from vnvoice.interval_geometry import OccupiedIndex
    except ImportError:
        OccupiedIndex=None
    index=OccupiedIndex(intervals) if OccupiedIndex else None
    query_times=[]; result=[]
    for _ in range(3):
        start=time.perf_counter()
        result=[index.visible(a,b) if index else [(x,y) for x,y in intervals if x<b and y>a] for a,b in targets]
        query_times.append(time.perf_counter()-start)
    print(json.dumps(dict(cues=len(cues),targets=len(spans),median_ms=statistics.median(times)*1000,output_sha256=digests[0],calls=reports[0][0],recovered=reports[0][1],planned=reports[0][2],deferred=reports[0][3],unresolved=reports[0][4],query_intervals=len(intervals),query_targets=len(targets),query_median_ms=statistics.median(query_times)*1000,query_sha256=hashlib.sha256(json.dumps(result).encode()).hexdigest(),query_matches=sum(map(len,result)),linear_pair_checks=len(intervals)*len(targets) if index is None else None),indent=2))

if __name__=='__main__': main()
