from vnvoice.subtitle_context_review import review
from vnvoice.video_tools import Cue
import pytest

ENDPOINT='http://127.0.0.1:8080/v1/chat/completions'

def run(cues, request, **kw):
    return review(cues, endpoint=ENDPOINT, model='test', request=request, **kw)

def test_selective_and_non_destructive():
    cues=[Cue(0,1000,'hello'),Cue(1000,2000,'hello'),Cue(2000,3000,'world')]
    def req(e,m,p):
        assert p['targets']==[2]
        return {'results':[{'id':2,'quote':'hello','replacement':'yellow','reason':'possible error'},{'id':1,'quote':'hello','replacement':'x','reason':'x'}]}
    r=run(cues,req)
    assert r['reviewed']==0 and not r['suggestions'] and r['invalid_batches']==1 and cues[1].text=='hello'

def test_duplicates_and_wrong_quote():
    cues=[Cue(0,1000,'a'),Cue(1000,2000,'a')]
    item={'id':2,'quote':'a','replacement':'b','reason':'x'}
    assert not run(cues,lambda *a:{'results':[item,item]})['suggestions']
    assert not run(cues,lambda *a:{'results':[dict(item,quote='z')]})['suggestions']

def test_budget_and_failure():
    cues=[Cue(i*1000,(i+1)*1000,'a') for i in range(5)]
    r=run(cues,lambda *a:{'results':[]},budget=1,batch_size=1)
    assert (r['calls'],r['reviewed'],r['unreviewed'])==(1,1,3)
    assert run(cues,lambda *a:None)['failed']

def test_no_candidates():
    assert run([Cue(0,1000,'ok')],lambda *a:pytest.fail('unnecessary call'))['calls']==0

def test_cancel():
    from threading import Event
    e=Event();e.set()
    with pytest.raises(InterruptedError): run([Cue(0,1000,'a'),Cue(1000,2000,'a')],lambda *a:None,cancel=e)

def test_managed_skips_model_when_no_work(monkeypatch):
    from vnvoice import local_ai_runtime
    from vnvoice.subtitle_context_review import managed_review
    monkeypatch.setattr(local_ai_runtime,'start',lambda **kw:pytest.fail('unnecessary startup'))
    assert managed_review([Cue(0,1000,'ok')])['calls']==0
    assert managed_review([Cue(0,1000,'a'),Cue(1000,2000,'a')],budget=0)['unreviewed']==1
