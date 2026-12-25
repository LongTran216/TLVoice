from types import SimpleNamespace as S
import threading
import pytest
from vnvoice.asr_recovery import recover_gaps, verify_recovered
from test_rc327_recognition import pcm

@pytest.mark.parametrize('kwargs',[{'fraction':0},{'max_candidates':0}])
def test_disabled_recovery_no_io(kwargs):
    old=S(start=0,end=1,text='a')
    assert recover_gaps(None,'missing.wav',[old],'zh',10,{},**kwargs)==[old]

def test_disabled_cancel():
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError):
        recover_gaps(None,'missing.wav',[],'zh',10,{},fraction=0,cancel=stop)

def test_clip_vad_to_real_pcm(tmp_path):
    class Model:
        lengths=[]
        def transcribe(self,a,**kw):
            self.lengths.append(len(a)); return iter([]),None
    m=Model()
    recover_gaps(m,pcm(tmp_path),[],'zh',20,{'beam_size':4},fraction=1,speech_spans=[(144000,320000)])
    assert m.lengths==[16000]

def test_no_independent_candidates_no_io():
    old=S(start=0,end=1,text='a')
    assert verify_recovered([old,S(start=float('nan'),end=2,text='b')],[old],'missing.wav',None)==[old]
