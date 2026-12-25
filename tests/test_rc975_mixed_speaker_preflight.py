import numpy as np
from vnvoice.speaker_refinement import split_mixed_clusters


def fixture(values):
    return [[i*2000,(i+1)*2000,'A'] for i in range(len(values))], np.repeat(values,200)


def test_duplicate_last_sample_costs_no_inference():
    turns,audio=fixture([.1,.2,.3,.1])
    calls=[]
    assert split_mixed_clusters(turns,audio,100,lambda x:calls.append(1))==(turns,0)
    assert calls==[]


def test_bad_last_sample_costs_no_inference():
    turns,audio=fixture([.1,.2,.3,0.])
    calls=[]
    assert split_mixed_clusters(turns,audio,100,lambda x:calls.append(1))==(turns,0)
    assert calls==[]


def test_ambiguous_pair_stops_immediately():
    turns,audio=fixture([.1,.2,.3,.4])
    calls=[]
    def extract(x):
        calls.append(1)
        return [1,0] if len(calls)==1 else [.7,np.sqrt(.51)]
    assert split_mixed_clusters(turns,audio,100,extract)==(turns,0)
    assert len(calls)==2


def test_preflight_preserves_budget_for_valid_later_cluster():
    turns,audio=fixture([.1,.2,.3,.1,.11,.21,.12,.22])
    for t in turns[4:]: t[2]='B'
    calls=[]
    def extract(x):
        calls.append(1)
        return [1,0] if x.mean()<.15 else [0,1]
    out,n=split_mixed_clusters(turns,audio,100,extract,budget=4)
    assert n==1 and len(calls)==4
    assert out[:4]==turns[:4] and out[4][2]==out[6][2]!=out[5][2]==out[7][2]
