import numpy as np
from vnvoice.speaker_refinement import refine

TURNS=[[0,1000,'Speaker 1'],[2000,3000,'Speaker 2']]
REGIONS={'Speaker 1':[(0,10),(10,20)],'Speaker 2':[(20,30),(30,40)]}

def run(values):
    calls=[]
    def extract(x):
        calls.append(float(x[0])); return [1,0]
    result,n=refine(TURNS,np.repeat(values,10),16000,extract,regions=REGIONS)
    return result,n,calls

def test_duplicate_within_bank_not_independent():
    result,n,calls=run([.1,.1,.2,.3])
    assert result==TURNS and n==0 and calls==[.2,.3]

def test_duplicate_across_banks_removed_from_both():
    result,n,calls=run([.1,.2,.1,.3])
    assert result==TURNS and n==0 and calls==[]

def test_distinct_pcm_identical_embeddings_still_merge():
    result,n,calls=run([.1,.2,.3,.4])
    assert n==1 and len(calls)==4 and result[0][2]==result[1][2]
    assert [x[:2] for x in result]==[x[:2] for x in TURNS]

def test_duplicate_removed_but_two_distinct_samples_remain():
    regions={'Speaker 1':[(0,10),(10,20),(20,30)],'Speaker 2':[(30,40),(40,50)]}
    calls=[]
    def extract(x): calls.append(float(x[0])); return [1,0]
    result,n=refine(TURNS,np.repeat([.1,.1,.2,.3,.4],10),16000,extract,regions=regions)
    assert n==1 and calls==[.1,.2,.3,.4]
