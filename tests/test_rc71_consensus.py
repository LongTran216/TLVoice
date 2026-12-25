from types import SimpleNamespace
import json
import pytest
from vnvoice.asr_consensus import decide, apply_consensus

@pytest.mark.parametrize('old,a,b,want', [
 ('你到底是谁','你到底是谁','你到底是谁','agreement'),
 ('萧言来到这里','萧炎来到这里','萧炎来到这里','replace'),
 ('萧言来到这里','萧炎来到这里','萧岩来到这里','review'),
 ('你好','你们','你们','review'),
 ('今天是123号','今天是124号','今天是124号','review'),
 ('你到底是谁','你到底是谁啊','你到底是谁啊','review'),
 ('hello world','hello word','hello word','review'),
])
def test_decide(old,a,b,want): assert decide(old,a,b)==want

def test_pipeline(tmp_path,monkeypatch):
 import vnvoice.chinese_asr as ca
 import vnvoice.emotional_dubbing as ed
 monkeypatch.setattr(ca,'resolve_gap_verifier',lambda name,lang:(name,{'path':'fake'},''))
 monkeypatch.setattr(ca,'create_recognizer',lambda name,*args:name)
 monkeypatch.setattr(ed,'analyse',lambda wav,cues,rec,**kw:[dict(row=i+1,reference_text='萧炎来到这里',event='speech') for i in kw['indices']])
 raw=[SimpleNamespace(start=0.,end=2.,text='萧言来到这里',words=[1],avg_logprob=-1.5,no_speech_prob=.1)]
 p=tmp_path/'report.json'; out=apply_consensus('fake',raw,'zh',p)
 assert out[0].text=='萧炎来到这里' and not out[0].words and out[0].end==2.
 assert raw[0].text=='萧言来到这里' and json.loads(p.read_text())['applied']==1
 monkeypatch.setattr(ca,'resolve_gap_verifier',lambda name,lang:('none',None,'missing') if name=='paraformer-zh' else (name,{'path':'fake'},''))
 assert apply_consensus('fake',raw,'zh',p)[0] is raw[0]
 assert json.loads(p.read_text())['applied']==0

def test_unsupported(tmp_path):
 raw=[object()]; assert apply_consensus('fake',raw,'vi',tmp_path/'r.json')==raw
