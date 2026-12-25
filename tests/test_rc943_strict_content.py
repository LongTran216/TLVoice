import copy
import pytest
from vnvoice.video_tools import Cue
from vnvoice.recognition_benchmark_metrics import evaluate, strict_content
from vnvoice.recognition_acceptance import compare_runs
from vnvoice.subtitle_benchmark import compare
from test_rc153_acceptance_suite import fake_report

@pytest.mark.parametrize('a,b',[('1.5','15'),('Không, đi','Không đi'),('now here','nowhere'),('US','us')])
def test_semantic_distinction(a,b):
    ref=[Cue(0,500,a)]; pred=[Cue(0,500,b)]
    assert compare(ref,pred)['cer']==0
    assert strict_content(ref,pred)['cer']>0

def test_normalization():
    assert strict_content([Cue(0,500,'café  test')],[Cue(0,250,'cafe\u0301'),Cue(250,500,'test')])['cer']==0

def reports():
    a=fake_report(10); b=copy.deepcopy(a)
    ref=[Cue(0,500,'1.5')]
    for r,p in [(a,ref),(b,[Cue(0,500,'15')])]:
        r['metrics']['recognition_diagnostics']=evaluate(ref,p,'zh')
    return a,b

def test_gate():
    a,b=reports(); result=compare_runs(a,b)
    assert result['checks']['strict_content_not_worse'] is False
    assert result['quality_gate']=='failed'

def test_missing():
    a,b=reports(); del b['metrics']['recognition_diagnostics']['strict_content']
    assert compare_runs(a,b)['quality_gate']=='inconclusive'

def test_invalid():
    a,b=reports(); b['metrics']['recognition_diagnostics']['strict_content']['cer']=0
    with pytest.raises(ValueError): compare_runs(a,b)

def test_suite_strict():
    from vnvoice.recognition_benchmark_metrics import suite_summary
    a,b=reports()
    ref=[Cue(0,500,'1.5')]
    for r,p in [(a,ref),(b,[Cue(0,500,'15')])]:
        r['identity']['duration_ms']=1000
        r['metrics']=dict(compare(ref,p),recognition_diagnostics=evaluate(ref,p,'zh'))
    assert suite_summary({('a',1):a,('a',2):b})['strict_cer']==pytest.approx(1/6)
    del b['metrics']['recognition_diagnostics']['strict_content']
    assert suite_summary({('a',1):a,('a',2):b})['strict_cer'] is None
