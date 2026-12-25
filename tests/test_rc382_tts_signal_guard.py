import numpy as np
import pytest
import soundfile as sf
from vnvoice.engine import VieNeuEngine, InvalidSynthesisAudio, validate_synthesis_samples, publish_synthesis_wav
from vnvoice import resource_runtime as resources, tts_idle

@pytest.mark.parametrize('audio', [np.array([]), np.array([np.nan]), np.array([np.inf]), np.array([-np.inf]), np.array([1+2j]), np.zeros((1,1,1)), None, np.r_[np.zeros(70000), np.nan]])
def test_invalid_samples(audio):
    with pytest.raises(InvalidSynthesisAudio):
        validate_synthesis_samples(audio)

@pytest.mark.parametrize('audio',[np.array([0., .000001, -1.2, 1.2]),np.zeros(100),np.arange(30,dtype=np.int16).reshape(5,6).T])
def test_valid_samples_unchanged(audio):
    before=audio.copy()
    validate_synthesis_samples(audio)
    np.testing.assert_array_equal(audio,before)

class SDK:
    def save(self,audio,path):
        sf.write(path,audio,24000,subtype='PCM_16')

@pytest.mark.parametrize('failure',['empty','broken','exception','publish'])
def test_preserve_old_output(tmp_path,monkeypatch,failure):
    dest=tmp_path/'out.wav'; dest.write_bytes(b'old')
    sdk=SDK()
    def save(audio,path):
        from pathlib import Path
        if failure=='empty': sf.write(path,np.array([],dtype='float32'),24000)
        elif failure=='broken': Path(path).write_bytes(b'bad')
        elif failure=='exception':
            Path(path).write_bytes(b'partial'); raise OSError('write failed')
        else: sf.write(path,audio,24000)
    monkeypatch.setattr(sdk,'save',save)
    if failure=='publish':
        import os
        def fail(*args): raise PermissionError('locked')
        monkeypatch.setattr(os,'replace',fail)
    with pytest.raises((InvalidSynthesisAudio,OSError)):
        publish_synthesis_wav(sdk,np.ones(10)*.1,dest)
    assert dest.read_bytes()==b'old'
    assert list(tmp_path.iterdir())==[dest]


def test_valid_output_bit_exact(tmp_path):
    x=np.linspace(-.8,.8,2400,dtype='float32'); sdk=SDK()
    a=tmp_path/'a.wav'; b=tmp_path/'b.wav'
    sdk.save(x,a); publish_synthesis_wav(sdk,x,b)
    assert a.read_bytes()==b.read_bytes()


def test_invalid_inference_never_saves(tmp_path,monkeypatch):
    e=VieNeuEngine(); e._tts=SDK(); e._threads=1; called=[]
    e._tts.infer=lambda *a,**k:np.array([float('nan')])
    e._tts.save=lambda *a:called.append(a)
    monkeypatch.setattr(resources,'memory_snapshot',lambda:{'available':10*2**30,'total':16*2**30})
    dest=tmp_path/'out.wav'; dest.write_bytes(b'old')
    with pytest.raises(InvalidSynthesisAudio): e.synthesize('Xin chào',str(dest))
    assert not called and dest.read_bytes()==b'old' and not e.ready
    assert e.performance_status()['completed']==0

@pytest.mark.parametrize('verify,failures,success',[(True,1,True),(True,2,False),(False,1,False)])
def test_bounded_long_retry(tmp_path,monkeypatch,verify,failures,success):
    from vnvoice import pipeline,service
    monkeypatch.setattr(pipeline,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr('vnvoice.db.add_job',lambda *a:None)
    monkeypatch.setattr('vnvoice.tts_memory.before_merge',lambda:False)
    class Fake:
        calls=0
        def synthesize(self,text,path,**kw):
            self.calls+=1
            if self.calls<=failures: raise InvalidSynthesisAudio('bad samples')
            sf.write(path,np.ones(800,dtype='float32')*.1,8000)
    fake=Fake();monkeypatch.setattr(service,'engine',fake)
    dest=tmp_path/'out.wav';dest.write_bytes(b'old')
    if success:
        pipeline.synthesize_long('Xin chào.',str(dest),verify_signal=verify)
        assert pipeline._valid_wav(dest)
    else:
        with pytest.raises(InvalidSynthesisAudio): pipeline.synthesize_long('Xin chào.',str(dest),verify_signal=verify)
        assert dest.read_bytes()==b'old'
    assert fake.calls==(2 if verify else 1)
