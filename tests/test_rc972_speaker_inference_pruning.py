import numpy as np
from vnvoice.speaker_refinement import refine


def test_all_conflicting_skip_inference():
    turns=[[0,2000,'Speaker 1'],[1000,3000,'Speaker 2']]
    regions={'Speaker 1':[(0,10),(10,20)],'Speaker 2':[(20,30),(30,40)]}
    def forbidden(x): raise AssertionError('impossible merge must not infer')
    assert refine(turns,np.ones(40)*.1,16000,forbidden,regions=regions)==(turns,0)


def test_only_eligible_labels_infer():
    turns=[[0,1000,'Speaker 1'],[500,2500,'Speaker 2'],[2000,3000,'Speaker 3']]
    regions={f'Speaker {i+1}':[(i*20,i*20+10),(i*20+10,i*20+20)] for i in range(3)}
    mono=np.repeat([.1,.11,.2,.21,.3,.31],10); calls=[]
    def extract(x): calls.append(x[0]); return [1,0]
    result,n=refine(turns,mono,16000,extract,regions=regions)
    assert n==1 and calls==[.1,.11,.3,.31]
    assert [t[:2] for t in result]==[t[:2] for t in turns]
    assert result[0][2]==result[2][2]!=result[1][2]


def test_single_usable_span_skips_inference():
    turns=[[0,1000,'Speaker 1'],[2000,3000,'Speaker 2']]
    regions={'Speaker 1':[(0,10),(10,20)],'Speaker 2':[(20,30),(30,40)]}
    mono=np.repeat([.1,0,.3,.31],10); calls=[]
    def extract(x): calls.append(x[0]); return [1,0]
    assert refine(turns,mono,16000,extract,regions=regions)==(turns,0)
    assert calls==[.3,.31]
