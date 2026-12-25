from dataclasses import replace
import pytest
from vnvoice.video_tools import Cue
from vnvoice.translation_quality import audit_translation
from vnvoice.subtitle_benchmark import coverage

def test_translation_warnings():
    a=Cue(0,1000,'你好 123',speaker='A')
    b=replace(a,text='你好 124')
    assert len(audit_translation([a],[b],'zh','vi')[0]['warnings'])==2
    assert audit_translation([a],[replace(a,text='Chào 123')],'zh','vi')==[]

@pytest.mark.parametrize('change',[{'start_ms':1},{'speaker':'B'},{'text':' '}])
def test_translation_guard(change):
    a=Cue(0,1000,'你好',speaker='A')
    with pytest.raises(ValueError): audit_translation([a],[replace(a,**change)])

def test_count():
    with pytest.raises(ValueError): audit_translation([Cue(0,1000,'a')],[])

def test_coverage():
    r=[Cue(0,1000,'a'),Cue(500,1500,'b')];p=[Cue(500,2000,'c')]
    d=coverage(r,p)
    assert (d['overlap_ms'],d['missed_ms'],d['extra_ms'])==(1000,500,500)
    assert coverage(r,[])['recall']==0

def test_signal_retry(tmp_path,monkeypatch):
    import wave
    from vnvoice import pipeline,service,db
    monkeypatch.setattr(pipeline,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr(db,'add_job',lambda *a:None)
    calls=[]
    def synth(text,path,**kw):
        calls.append(text)
        with wave.open(path,'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)
            w.writeframes((b'\x00\x00' if len(calls)==1 else b'\x00\x10')*16000)
    monkeypatch.setattr(service.engine,'synthesize',synth)
    monkeypatch.setattr(pipeline,'concat_audio',lambda inputs,out,**kw:pipeline.shutil_copy(inputs[0],out))
    out=tmp_path/'out.wav'
    pipeline.synthesize_long('Xin chào',str(out),verify_signal=True)
    assert out.exists() and len(calls)==2
    pipeline.synthesize_long('Xin chào',str(out),verify_signal=True)
    assert len(calls)==2
