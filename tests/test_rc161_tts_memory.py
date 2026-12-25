import json
import wave
import pytest
from vnvoice import tts_memory as m, resource_runtime as r
from vnvoice.engine import VieNeuEngine

@pytest.mark.parametrize('loaded,available,paused',[(True,600,True),(True,900,False),(False,1500,True),(False,2500,False)])
def test_memory_admission(monkeypatch,loaded,available,paused):
    e=VieNeuEngine(); e._tts=object() if loaded else None
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':available*m.MIB})
    monkeypatch.setattr(m.gc,'collect',lambda:None)
    if paused:
        with pytest.raises(m.TTSMemoryPause): m.check_inference(e)
        assert not e.ready
    else:
        m.check_inference(e)
        assert e.ready==loaded

def test_transient_pressure(monkeypatch):
    e=VieNeuEngine(); e._tts=object()
    samples=iter([600,900]); monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':next(samples)*m.MIB})
    monkeypatch.setattr(m.gc,'collect',lambda:None)
    m.check_inference(e); assert e.ready

def test_admission_unlock(monkeypatch):
    e=VieNeuEngine(); e._tts=object()
    monkeypatch.setattr(r,'memory_snapshot',lambda:{'available':600*m.MIB})
    with pytest.raises(m.TTSMemoryPause): e.synthesize('hello','unused.wav')
    assert not e.ready and r.resource_status()['active_model_scopes']==0

def test_checkpoint_resume(tmp_path,monkeypatch):
    from vnvoice import pipeline,service
    monkeypatch.setattr(pipeline,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr('vnvoice.db.add_job',lambda *a:None)
    monkeypatch.setattr(m,'before_merge',lambda:False)
    calls=[]
    class Fake:
        pause=True
        def synthesize(self,text,path,**kw):
            if self.pause and calls: raise m.TTSMemoryPause('low RAM')
            calls.append(text)
            with wave.open(path,'wb') as w:
                w.setparams((1,2,8000,0,'NONE','')); w.writeframes(b'\x01\x00'*800)
    e=Fake(); monkeypatch.setattr(service,'engine',e)
    text='Câu văn để kiểm tra checkpoint. '*100; out=tmp_path/'out.wav'
    out.write_bytes(b'old')
    with pytest.raises(m.TTSMemoryPause): pipeline.synthesize_long(text,str(out),chunk_size=500)
    state=json.loads(next((tmp_path/'projects').glob('*/progress.json')).read_text())
    assert state['status']=='paused' and state['completed']==1 and out.read_bytes()==b'old'
    e.pause=False; pipeline.synthesize_long(text,str(out),chunk_size=500)
    assert len(calls)==state['total'] and len(calls)>1
    assert pipeline._valid_wav(out)
