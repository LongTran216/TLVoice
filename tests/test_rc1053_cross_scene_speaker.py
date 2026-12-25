import numpy as np
import pytest
from vnvoice.speaker_refinement import refine, sample_regions


def fixture(kind):
    turns=[]; mono=np.zeros(12*2200*16,dtype=np.float32)
    for i in range(12):
        a=i*2200; b=a+2000; label=f'Speaker {i%2+1}'
        turns.append([a,b,label,None]); mono[a*16:b*16]=.05+i*.01
    primary=sample_regions(turns,16000,len(mono))
    for k,(a,b) in enumerate(primary['Speaker 1']):
        if kind=='duplicate':mono[a:b]=.08
        if kind=='silence':mono[a:b]=0
        if kind=='clipping':mono[a:b]=1
        if kind=='cross':mono[a:b]=mono[primary['Speaker 2'][k][0]:primary['Speaker 2'][k][1]]
    return turns,mono

@pytest.mark.parametrize('kind',['duplicate','silence','clipping'])
def test_reserve_recovers_valid_bank(kind):
    turns,mono=fixture(kind); calls=[]
    def extract(x): calls.append(float(x.mean()));return [1,0]
    rows,n=refine(turns,mono,16000,extract)
    assert n==1 and len(calls)<=8
    assert [r[:2] for r in rows]==[r[:2] for r in turns]


def test_cross_label_copies_do_not_merge():
    turns,mono=fixture('cross')
    # Both banks have independent reserve spans; copies themselves must not enter the model.
    copied={float(mono[a:b].mean()) for a,b in sample_regions(turns,16000,len(mono))['Speaker 2']}
    calls=[]
    rows,n=refine(turns,mono,16000,lambda x:(calls.append(float(x.mean())) or [1,0]))
    assert n==1 and len(calls)==4 and not copied.intersection(calls)


def test_reserve_plan_bounded_and_primary_unchanged():
    turns=[[i*2200,i*2200+2000,'A'] for i in range(100)]
    p=sample_regions(turns,16000,4000000); r=sample_regions(turns,16000,4000000,4,8)
    assert r['A'][:4]==p['A'] and len(set(r['A']))==12


def test_valid_primary_evidence_remains_preferred():
    turns,mono=fixture('none'); expected=[]
    for spans in sample_regions(turns,16000,len(mono)).values():
        expected.extend(float(mono[a:b].mean()) for a,b in spans)
    calls=[]; assert refine(turns,mono,16000,lambda x:(calls.append(float(x.mean())) or [1,0]))[1]==1
    assert calls==expected


def test_overlap_pruned_bank_still_owns_copied_pcm():
    turns=[[0,1000,'Speaker 1'],[500,2500,'Speaker 2'],[2000,3000,'Speaker 3']]
    regions={f'Speaker {i+1}':[(i*20,i*20+10),(i*20+10,i*20+20)] for i in range(3)}
    mono=np.repeat([.1,.11,.1,.21,.3,.31],10);calls=[]
    result,n=refine(turns,mono,16000,lambda x:(calls.append(x[0]) or [1,0]),regions=regions)
    assert n==0 and result==turns and .1 not in calls


def test_secondary_still_vetoes_reserve():
    turns,mono=fixture('duplicate')
    assert refine(turns,mono,16000,lambda x:[1,0],lambda x:None)[1]==0
