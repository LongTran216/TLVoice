import numpy as np
from vnvoice.speaker_refinement import refine, normalize_bank


def fixture():
    turns=[[0,1000,'Speaker 1'],[2000,3000,'Speaker 2']]
    return turns,np.repeat([.10,.11,.12,.13,.14,.15],10),{'Speaker 1':[(0,10),(10,20),(20,30)],'Speaker 2':[(30,40),(40,50),(50,60)]}


def test_secondary_missing_sample_vetoes_merge():
    turns,mono,regions=fixture()
    calls=iter([[1,0],None,[1,0],[1,0],[1,0],[1,0]])
    assert refine(turns,mono,16000,lambda x:[1,0],lambda x:next(calls),regions=regions)[1]==0


def test_secondary_complete_evidence_allows_merge():
    turns,mono,regions=fixture()
    assert refine(turns,mono,16000,lambda x:[1,0],lambda x:[1,0],regions=regions)[1]==1


def test_invalid_and_overlapping_spans_not_counted():
    turns,mono,regions=fixture()
    regions['Speaker 1']=[(-10,0),(0,10),(0,10),(5,15),(55,65)]
    calls=[]
    def extract(x): calls.append(len(x)); return [1,0]
    assert refine(turns,mono,16000,extract,regions=regions)[1]==0
    assert calls==[10,10,10]


def test_overflowed_norm_rejected():
    with np.errstate(over='ignore'):
        assert normalize_bank({'A':[[1e308,0],[1e308,0]]},threshold=0)=={}
