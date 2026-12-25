from types import SimpleNamespace as S
from test_rc121_coverage import pcm, Model, row
from vnvoice.coverage_asr import audit_coverage
from vnvoice.recall_verifier import confirm_pending,select_verifier
class Verifier:
    def __init__(self,text): self.text=text
    def create_stream(self): return S(accept_waveform=lambda *a:None,result=S(text=self.text))
    def decode_stream(self,s): pass

def test_independent_rescue(pcm):
    pending=[]
    out,r=audit_coverage(Model(['甲','乙','']),pcm,pcm,[],'zh',3,{'beam_size':6},bandpass=pcm,pending=pending)
    r.update(independent_checked=0,independent_recovered=0)
    out=confirm_pending(out,pending,pcm,Verifier('乙'),r)
    assert [s.text for s in out]==['乙'] and r['independent_recovered']==1 and not r['unresolved']

def test_no_agreement(pcm):
    pending=[]
    out,r=audit_coverage(Model(['甲','乙']),pcm,pcm,[],'zh',3,{'beam_size':6},pending=pending)
    r.update(independent_checked=0,independent_recovered=0)
    assert not confirm_pending(out,pending,pcm,Verifier('丙'),r) and r['unresolved']

def test_model_selection():
    def inspect(name): return dict(ready=name=='sensevoice',path=name)
    assert select_verifier('zh',inspect=inspect)[0]=='sensevoice'
    assert select_verifier('vi',inspect=inspect)==('none',None)

def test_preserve_existing(pcm):
    old=row(.1,.4,'原');r=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[])
    assert confirm_pending([old],[(0,1,[[row(.1,.4,'乙')]])],pcm,Verifier('乙'),r)==[old]
