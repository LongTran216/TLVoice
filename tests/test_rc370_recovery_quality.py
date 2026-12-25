import numpy as np
import pytest
from vnvoice.music_subtitles import _nonzero_frame_runs
from vnvoice.recovery_benchmark import evaluate_recovery
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('size',[0,1,1599,1600,1601,160000])
def test_frame_parity(size):
    rng=np.random.default_rng(370)
    x=np.zeros(size,np.float32)
    if size: x[rng.integers(0,size,size=max(1,size//5000))]=.000031
    expected=[]
    for a in range(0,size,1600):
        b=min(size,a+1600)
        if np.any(x[a:b]):
            if expected and expected[-1][1]==a: expected[-1]=(expected[-1][0],b)
            else: expected.append((a,b))
    assert _nonzero_frame_runs(x)==expected

def test_recovery_benchmark():
    ref=[Cue(0,1000,'你好'),Cue(1000,2000,'再见'),Cue(3000,4000,'你好')]
    before=[ref[0],ref[2]]
    report=evaluate_recovery(ref,before,ref,primary_seconds=20,recovery_seconds=5,duration_seconds=4)
    assert report['uncovered_before']==1 and report['uncovered_after']==0
    assert report['newly_covered']==1 and report['cer_delta']==pytest.approx(-1/3)
    assert report['recovery_to_primary']==.25

def test_coverage_not_semantics():
    ref=[Cue(0,1000,'你好')]; after=[Cue(0,1000,'错误')]
    r=evaluate_recovery(ref,[],after)
    assert r['newly_covered']==1 and r['after']['cer']==1

def test_overlapping_prediction_and_empty_text():
    r=evaluate_recovery([Cue(0,1000,'a')],[],[Cue(0,600,'a'),Cue(300,900,'b'),Cue(900,1000,' ')])
    assert r['cue_coverage_changes'][0]['after']==.9
    assert r['after']['coverage']['recall']==.9
    assert r['uncovered_reference_rows_before']==[1] and r['uncovered_reference_rows_after']==[]

@pytest.mark.parametrize('v',[0,-1,float('nan'),True])
def test_invalid_time(v):
    with pytest.raises(ValueError): evaluate_recovery([Cue(0,1000,'a')],[],[],recovery_seconds=v)
