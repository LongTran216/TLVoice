import pytest
from vnvoice.speaker_context_review import review,managed_review
from vnvoice.speaker_report import build_report
from vnvoice.video_tools import Cue
from vnvoice import local_ai_runtime

END='http://127.0.0.1:8080/v1/chat/completions'
def fixture():
    return build_report([Cue(0,1000,'first',speaker='Chưa rõ'),Cue(1000,2000,'second',speaker='Chưa rõ'),Cue(2000,3000,'third',speaker='Speaker A'),Cue(40000,41000,'distant',speaker='Speaker B')],[1])
def call(report,request,**kw):return review(report,endpoint=END,model='test',request=request,**kw)
def test_report_only_and_locked():
    r=fixture(); before=repr(r)
    def req(e,m,p):
        assert p['targets']==[1] and [x['row'] for x in p['context']]==[1,2,3]
        return {'results':[{'row':1,'quote':'first','kind':'turn_change','reason':'possible change','label':'Speaker B'}]}
    o=call(r,req);assert o['reviewed']==1 and o['suggestions'][0]['label']=='Chưa rõ' and repr(r)==before
@pytest.mark.parametrize('bad',[{'row':2,'quote':'second','kind':'turn_change','reason':'x'},{'row':1,'quote':'invented','kind':'turn_change','reason':'x'},{'row':1,'quote':'first','kind':'gender','reason':'x'}])
def test_invalid(bad):
    o=call(fixture(),lambda *a:{'results':[bad]});assert o['invalid_batches']==1 and not o['suggestions'] and o['unreviewed']==1
def test_duplicate():
    item={'row':1,'quote':'first','kind':'narration','reason':'x'}
    assert call(fixture(),lambda *a:{'results':[item,item]})['invalid_batches']==1
def test_budget_zero_no_start(monkeypatch):
    monkeypatch.setattr(local_ai_runtime,'start',lambda **k:pytest.fail('unexpected start'))
    assert managed_review(fixture(),budget=0)['calls']==0
def test_failure_no_change():
    def fail(*a):raise OSError('no service')
    assert call(fixture(),fail)['failed']
def test_cancel():
    from threading import Event
    e=Event();e.set()
    with pytest.raises(InterruptedError):call(fixture(),lambda *a:pytest.fail('unexpected request'),cancel=e)
