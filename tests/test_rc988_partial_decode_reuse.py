import wave
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice import gap_batch_asr as g
from vnvoice.recovery_policy import DecodeBudget
from test_rc339_gap_packing import segment
from test_rc342_acoustic_planning import write

@pytest.mark.parametrize('kind',['partial','rejected','invalid','changed','auto'])
def test_exact_partial_evidence(tmp_path,monkeypatch,kind):
    audio=np.full(50*16000,2000,dtype=np.int16)
    if kind=='changed': audio[25*16000+1]=2001
    p=write(tmp_path/'a.wav',audio)
    regions=[(0,12000),(12000,24000),(25000,37000),(37000,49000)]
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            row=segment(.1,.4)
            if kind=='rejected': row.avg_logprob=-2.
            if kind=='invalid': row.avg_logprob=float('nan')
            return iter([row]),S(language='zh')
    def run(limit):
        monkeypatch.setattr(g,'DECODE_REUSE_LIMIT',limit)
        m=Model()
        with wave.open(str(p),'rb') as f:
            result=g.recognize_packed(m,f,regions,'auto' if kind=='auto' else 'zh',dict(beam_size=5,patience=1),retry=False,budget=DecodeBudget(2,60))
        return result,m.calls
    old,a=run(0); new,b=run(1048576)
    assert old==new and a==2
    assert new.packed_report['remaining_ms']==old.packed_report['remaining_ms']
    assert b==(1 if kind in ('partial','rejected') else 2)
    assert new.packed_report['exact_partial_decode_hits']==(1 if b==1 else 0)
    if kind=='partial': assert [(c.start_ms,c.end_ms) for c in new]==[(100,400),(25100,25400)]
    if kind=='rejected': assert not new

def test_partial_reuse_does_not_skip_changed_alternate(tmp_path,monkeypatch):
    from vnvoice import acoustic_intelligence
    monkeypatch.setattr(acoustic_intelligence,'recovery_view',lambda x:(x*.5,'gain'))
    p=write(tmp_path/'a.wav',np.full(50*16000,2000,dtype=np.int16))
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            rows=[segment(.1,.4)] if x.max()>.05 else [segment(.1,.4),segment(12.7,13.)]
            return iter(rows),S(language='zh')
    def run(limit):
        monkeypatch.setattr(g,'DECODE_REUSE_LIMIT',limit)
        m=Model()
        with wave.open(str(p),'rb') as f:
            out=g.recognize_packed(m,f,[(0,12000),(12000,24000),(25000,37000),(37000,49000)],'zh',dict(beam_size=5,patience=1))
        return out,m.calls
    old,a=run(0); new,b=run(1048576)
    assert old==new and a==3 and b==2
    assert new.packed_report['alternate_calls']==1
    assert [(c.start_ms,c.end_ms) for c in new]==[(100,400),(12100,12400),(25100,25400),(37100,37400)]
