"""Deterministic synthetic benchmark; optional original RC1058 source tree."""
import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from vnvoice.speaker_identity_verify import _ContextAnchorIndex, verify_context
from vnvoice.subtitle_dubbing import _nonzero_edge


def measure(fn, repeat=3):
    times=[]
    for _ in range(repeat):
        start=perf_counter(); result=fn(); times.append((perf_counter()-start)*1000)
    return statistics.median(times), result


def hash_result(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,help='Extracted RC1058 root (optional)')
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    n=30000
    regions=[(i*1100,i*1100+1000) for i in range(n)]
    timing=[SimpleNamespace(start_ms=a,end_ms=b) for a,b in regions]
    anchors=defaultdict(list)
    for i in range(n): anchors[str(i%4)].append(i)
    queries=[(str(i%4),*regions[i]) for i in range(20,n-20,40)]
    def old_queries():
        out=[]
        for s,a,b in queries:
            before=sorted((j for j in anchors[s] if 0<=a-regions[j][1]<=30000),key=lambda j:regions[j][1],reverse=True)
            after=sorted((j for j in anchors[s] if 0<=regions[j][0]-b<=30000),key=lambda j:regions[j][0])
            rivals=[j for label,js in anchors.items() if label!=s for j in js if max(0,a-timing[j].end_ms,timing[j].start_ms-b)<=30000]
            out.append((before,after,rivals))
        return out
    def new_queries():
        ix=_ContextAnchorIndex(regions,timing,anchors,anchors)
        return [(*ix.nearby(s,a,b),ix.nearby_rivals(s,SimpleNamespace(start_ms=a,end_ms=b))) for s,a,b in queries]
    old_ms,old=measure(old_queries); new_ms,new=measure(new_queries)
    assert old==new
    block=np.arange(1,120001,dtype=np.int32).astype(np.int16)
    # dense PCM including zeros, signed extremes; both edges must match.
    def old_edges():
        out=[]
        for _ in range(1000):
            a=np.flatnonzero(block); b=np.flatnonzero(block)
            out.append((int(a[0]),int(b[-1])))
        return out
    def new_edges(): return [(_nonzero_edge(block),_nonzero_edge(block,last=True)) for _ in range(1000)]
    old_e,x=measure(old_edges,5);new_e,y=measure(new_edges,5); assert x==y
    result={'query':{'rows':n,'queries':len(queries),'old_ms':old_ms,'new_ms':new_ms,'sha256':hash_result(new),'includes_index_build':True},'edges':{'samples_per_block':len(block),'iterations':1000,'old_ms':old_e,'new_ms':new_e,'nonzero_index_bytes':int(np.flatnonzero(block).nbytes),'new_boolean_mask_bytes':int(block.size),'sha256':hash_result(y)}}
    if args.baseline:
        from vnvoice.speaker_quality import CueAssessment
        from vnvoice.speech_timing import SpeechTiming
        from vnvoice.voice_classifier import LABELS
        spec=importlib.util.spec_from_file_location('vnvoice._rc1058_verify',args.baseline/'src/vnvoice/speaker_identity_verify.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        n=1600; r=[(i*1100,i*1100+1000) for i in range(n)]
        a=[CueAssessment(str(i%2),.96,False,False) for i in range(n)]
        v=[(LABELS[i%2],.81 if i%5==0 else .97) for i in range(n)]
        t=[SpeechTiming(x,y,y-x,1,()) for x,y in r]
        pcm=np.zeros(r[-1][1]*16,dtype=np.int16)
        for i,(x,y) in enumerate(r): pcm[x*16:y*16]=(1000+i)*(1 if i%2==0 else -1)
        def run(fn):
            calls=[]
            def extract(x):
                calls.append(hashlib.sha256(x.tobytes()).hexdigest())
                return [1.,0.] if x.mean()>0 else [0.,1.]
            verdict=fn(r,a,v,t,pcm,extract)
            return verdict,calls
        a_ms,a_out=measure(lambda:run(mod.verify_context)); b_ms,b_out=measure(lambda:run(verify_context))
        assert a_out==b_out
        result['verifier']={'cues':n,'pending':len(b_out[0]),'embedding_calls':len(b_out[1]),'old_ms':a_ms,'new_ms':b_ms,'sha256':hash_result(b_out),'pcm_bytes':pcm.nbytes,'mock_embedding':True}
    text=json.dumps(result,indent=2);print(text)
    if args.output: args.output.write_text(text+'\n',encoding='utf-8')

if __name__=='__main__': main()
