import numpy as np
import pytest
from types import SimpleNamespace
from collections import defaultdict
from vnvoice.interval_index import IntervalIndex
from vnvoice.speaker_identity_verify import _ContextAnchorIndex
from vnvoice.subtitle_dubbing import _nonzero_edge, digital_padding_bounds, trim_conflicting_tail

@pytest.mark.parametrize('touching',[False,True])
def test_interval_query_matches_brute_force(touching):
    rng=np.random.default_rng(1059)
    rows=[(int(a),int(a+b)) for a,b in zip(rng.integers(0,100000,3000),rng.integers(1,900,3000))]
    rows += [(0,100000),(100,200),(200,300),(300,300)]
    index=IntervalIndex(rows,lambda x:x)
    for a,b in [(100,200),(200,200),(200,300),(0,100000)]+[(int(a),int(a+50)) for a in rng.integers(0,100000,100)]:
        expected=[i for i,(x,y) in enumerate(rows) if x<y and ((x<=b and y>=a) if touching else (a<b and x<b and y>a))]
        assert index.hits(a,b,touching=touching)==expected

@pytest.mark.parametrize('seed',range(4))
def test_context_nearby_matches_legacy(seed):
    rng=np.random.default_rng(seed)
    regions=[(int(a),int(a+b)) for a,b in zip(rng.integers(0,1000000,4000),rng.integers(1000,6000,4000))]
    regions += [(1000,2000),(1000,2000),(32000,33000),(0,100000),(63000,64000)]
    timing=[SimpleNamespace(start_ms=a+100,end_ms=b-100) for a,b in regions]
    # Exact tie and 30-second boundaries, plus long preceding interval.
    timing[-1]=SimpleNamespace(start_ms=63000,end_ms=64000)
    anchors=defaultdict(list); rivals=defaultdict(list)
    for j in range(len(regions)):
        speaker=str(j%4);anchors[speaker].append(j);rivals[speaker].append(j)
    index=_ContextAnchorIndex(regions,timing,anchors,rivals)
    for a,b in [(32000,33000),(33000,34000),(130000,131000)]+[regions[j] for j in range(0,4000,29)]:
        for speaker in ('0','2','missing'):
            before=sorted((j for j in anchors[speaker] if 0<=a-regions[j][1]<=30000),key=lambda j:regions[j][1],reverse=True)
            after=sorted((j for j in anchors[speaker] if 0<=regions[j][0]-b<=30000),key=lambda j:regions[j][0])
            assert index.nearby(speaker,a,b)==(before,after)
            ev=SimpleNamespace(start_ms=a,end_ms=b)
            expected=[j for s,js in rivals.items() if s!=speaker for j in js if max(0,a-timing[j].end_ms,timing[j].start_ms-b)<=30000]
            assert index.nearby_rivals(speaker,ev)==expected

@pytest.mark.parametrize('x',[[],[0],[1],[-32768],[0,0,0],[0,-32768,0,1,0],[1,0,0],[0,0,1],list(range(-100,100))])
def test_nonzero_edges(x):
    x=np.asarray(x,dtype=np.int16); nz=np.flatnonzero(x)
    assert _nonzero_edge(x)==(int(nz[0]) if len(nz) else None)
    assert _nonzero_edge(x,last=True)==(int(nz[-1]) if len(nz) else None)

@pytest.mark.parametrize('n',[1,120000,120001,240001])
def test_padding_bounds_exact(tmp_path,n):
    import soundfile as sf
    x=np.zeros(n+1000,dtype=np.int16);x[n-1]=-32768;x[n]=1
    p=tmp_path/'a.wav';sf.write(p,x,24000,subtype='PCM_16')
    with sf.SoundFile(p) as f:
        assert digital_padding_bounds(f,24000,40)==(max(0,n-1-960),min(len(x),n+1+960))
    out=tmp_path/'b.wav'
    assert trim_conflicting_tail(p,out,1000,24000,40)==n+1+960
    np.testing.assert_array_equal(sf.read(out,dtype='int16')[0],x[:n+1+960])


def test_anchor_ties_and_inclusive_horizon():
    r=[(0,1000),(0,1000),(32000,33000),(63000,64000),(63000,64000),(0,100000),(64001,65001)]
    t=[SimpleNamespace(start_ms=a,end_ms=b) for a,b in r]
    anchors={'A':[0,1,2,3,4]}; rivals={'A':[0,1,2,3,4], 'B':[5,6]}
    index=_ContextAnchorIndex(r,t,anchors,rivals)
    assert index.nearby('A',31000,33000)==([0,1],[3,4])
    assert index.nearby_rivals('A',SimpleNamespace(start_ms=32000,end_ms=34000))==[5]
    assert index.nearby_rivals('A',SimpleNamespace(start_ms=32000,end_ms=34001))==[5,6]
