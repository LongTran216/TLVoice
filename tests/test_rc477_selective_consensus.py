import json
from types import SimpleNamespace as S
import pytest
from vnvoice.asr_consensus import apply_consensus

@pytest.mark.parametrize('first,event,second,expected',[
 ('萧炎来到这里','speech','萧炎来到这里',True),
 ('萧炎来到这里','speech','萧岩来到这里',False),
 ('萧炎来到这里','music',None,False),
 ('完全不同的话','speech',None,False),
 ('','speech',None,False),
])
def test_selective(tmp_path,monkeypatch,first,event,second,expected):
 from vnvoice import chinese_asr as ca, emotional_dubbing as ed
 monkeypatch.setattr(ca,'resolve_gap_verifier',lambda n,l:(n,{'path':'fake'},''))
 calls=[]
 monkeypatch.setattr(ca,'create_recognizer',lambda n,*a:calls.append(n) or n)
 def analyse(w,c,r,**kw):
  assert r=='sensevoice' or second is not None
  return [dict(row=i+1,reference_text=first if r=='sensevoice' else second,event=event if r=='sensevoice' else '') for i in kw['indices']]
 monkeypatch.setattr(ed,'analyse',analyse)
 raw=[S(start=0.,end=2.,text='萧言来到这里',words=[1],avg_logprob=-1.5,no_speech_prob=.1)]
 p=tmp_path/'report.json'; result=apply_consensus('fake',raw,'zh',p)
 assert (result[0].text!=raw[0].text)==expected
 assert len(calls)==(1 if second is None else 2)
 assert json.loads(p.read_text())['skipped_second_policy']==int(second is None)

def test_engine_failure(tmp_path,monkeypatch):
 from vnvoice import chinese_asr as ca
 monkeypatch.setattr(ca,'resolve_gap_verifier',lambda n,l:(n,{'path':'fake'},''))
 def fail(*a): raise RuntimeError('model')
 monkeypatch.setattr(ca,'create_recognizer',fail)
 raw=[S(start=0.,end=2.,text='萧言来到这里',words=[],avg_logprob=-1.5,no_speech_prob=.1)]
 p=tmp_path/'report.json'
 assert apply_consensus('fake',raw,'zh',p)==raw
 assert json.loads(p.read_text())['warnings']
