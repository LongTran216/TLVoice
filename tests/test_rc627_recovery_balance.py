from contextlib import nullcontext
from types import SimpleNamespace
import pytest
import soundfile as sf
import numpy as np
from vnvoice.speech_verification import compare_transcript, recovery_content_guard, retry_reviewed_chunks
from vnvoice.dubbing_quality import review_dubbing

EXPECTED='abcdefghij'
@pytest.mark.parametrize('observed,reason',[('abcdef','deficit'),('abcdefghijklmn','excess')])
def test_lower_cer_can_hide_length_regression(observed,reason):
    old=compare_transcript(EXPECTED,'xxxxx fghij')
    new=compare_transcript(EXPECTED,observed)
    assert new['cer']<old['cer']
    assert reason in recovery_content_guard(EXPECTED,old,new)
    assert recovery_content_guard(EXPECTED,old,compare_transcript(EXPECTED,EXPECTED)) is None

@pytest.mark.parametrize('observed,accepted',[('abcdef',False),('abcdefghijklmn',False),(EXPECTED,True)])
@pytest.mark.parametrize('mode',['narration','dubbing'])
def test_recovery_balance_integration(tmp_path,monkeypatch,observed,accepted,mode):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    p=tmp_path/'old.wav'; sf.write(p,np.ones(2400)*.1,24000); original=p.read_bytes()
    old=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(EXPECTED,'xxxxxfghij'))])
    new=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(EXPECTED,observed))])
    def synth(t,path,**kw): sf.write(path,np.ones(2000)*.2,24000)
    if mode=='narration':
        r=retry_reviewed_chunks([EXPECTED],[p],old,synthesize=synth,acceptable=lambda q:True,reviewer=lambda *a,**kw:new)
        assert (p.read_bytes()!=original)==accepted
    else:
        calls=iter([old,new])
        out,r=review_dubbing([SimpleNamespace(text=EXPECTED)],[p],['voice'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=lambda *a,**kw:next(calls))
        assert (out[0]!=p)==accepted
        assert p.read_bytes()==original
    assert (r['chunks'][0]['retry']=='accepted')==accepted
    assert ('retry_guard' in r['chunks'][0])!=accepted

def test_small_difference_and_legacy():
    assert recovery_content_guard(EXPECTED,{},dict(observed='abc')) is None
    assert recovery_content_guard(EXPECTED,dict(observed=EXPECTED),dict(observed='abcdefgh')) is None
