import numpy as np
from vnvoice.speaker_refinement import split_mixed_clusters


def fixture(n):
    return [[i*2000,(i+1)*2000,'A'] for i in range(n)], np.repeat(np.linspace(.1,.4,n),200)


def test_three_singletons_cannot_be_repaired_by_one_remaining_turn():
    turns, audio = fixture(4)
    calls=[]
    def extract(x):
        calls.append(1)
        return np.eye(4)[len(calls)-1]
    assert split_mixed_clusters(turns,audio,100,extract)==(turns,0)
    assert len(calls)==3


def test_single_component_with_one_remaining_turn_cannot_split():
    turns,audio=fixture(4)
    calls=[]
    def extract(x):
        calls.append(1)
        return [1,0]
    assert split_mixed_clusters(turns,audio,100,extract)==(turns,0)
    assert len(calls)==3


def test_nontransitive_strong_edges_rejected_early():
    turns,audio=fixture(6)
    calls=[]
    vectors=[[1,0],[0,1],[2**-.5,2**-.5]]
    def extract(x):
        calls.append(1)
        return vectors[len(calls)-1]
    assert split_mixed_clusters(turns,audio,100,extract,within=.7,between=.2)==(turns,0)
    assert len(calls)==3


def test_valid_two_groups_still_require_all_evidence():
    turns,audio=fixture(4)
    calls=[]
    def extract(x):
        calls.append(1)
        return [1,0] if len(calls)%2 else [0,1]
    result,n=split_mixed_clusters(turns,audio,100,extract)
    assert n==1 and len(calls)==4
    assert result[0][2]==result[2][2]!=result[1][2]==result[3][2]
