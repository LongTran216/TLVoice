import numpy as np
from vnvoice.speaker_refinement import split_mixed_clusters
from vnvoice.speaker_quality import SpeakerTurnIndex
from vnvoice.speaker_diarization import SpeakerTurn


def test_three_distinct_groups_and_budget():
    rate=100
    turns=[[i*2000,(i+1)*2000,'A'] for i in range(12)]
    audio=np.repeat([.1+(i%3)*.2+i*.001 for i in range(12)],200)
    calls=[]
    def extract(x):
        calls.append(1)
        return np.eye(3)[round((x.mean()-.1)/.2)]
    out,n=split_mixed_clusters(turns,audio,rate,extract)
    assert n==2 and len(calls)==12
    assert [t[:2] for t in out]==[t[:2] for t in turns]
    assert len({t[2] for t in out})==3
    assert all(out[i][2]==out[i%3][2] for i in range(12))
    assert split_mixed_clusters(turns,audio,rate,extract,budget=11)==(turns,0)


def test_duplicate_pcm_not_independent():
    turns=[[i*2000,(i+1)*2000,'A'] for i in range(4)]
    audio=np.repeat([.1,.2,.1,.2],200)
    assert split_mixed_clusters(turns,audio,100,lambda x:[1,0] if x.mean()<.15 else [0,1])==(turns,0)


def test_ambiguous_bridge_rejected():
    turns=[[i*2000,(i+1)*2000,'A'] for i in range(6)]
    audio=np.repeat([.1,.11,.3,.31,.5,.51],200)
    vec=np.array([[1,0],[.9,.43589],[.62,.7846]])
    assert split_mixed_clusters(turns,audio,100,lambda x:vec[round((x.mean()-.1)/.2)])==(turns,0)


def test_interval_index_excludes_expired_nested_turn():
    a=SpeakerTurn(0,10000,'A');b=SpeakerTurn(100,200,'B');c=SpeakerTurn(8000,9000,'C')
    idx=SpeakerTurnIndex([a,b,c])
    assert idx.intersecting(8000,8500)==(a,c)
    assert idx.intersecting(8000,8000)==()
