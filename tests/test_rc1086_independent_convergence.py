import wave
from types import SimpleNamespace as S
from unittest.mock import Mock
import numpy as np
import pytest
from vnvoice import chinese_asr, independent_content as ic, contextual_denoise as dsp

def fixture(tmp_path):
    p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed'))
        f.writeframes(np.full(32000,2000,dtype='<i2').tobytes())
    root=tmp_path/'model';root.mkdir()
    for n in chinese_asr.model_files('zipformer-vi'):(root/n).write_bytes(b'model')
    return p,{'path':str(root),'ready':True}

def test_zipformer_optional_verifier(tmp_path):
    root=tmp_path/'models/asr/zipformer-vi';root.mkdir(parents=True)
    for n in chinese_asr.model_files('zipformer-vi'):(root/n).write_bytes(b'file')
    assert chinese_asr.inspect_asr('zipformer-vi',tmp_path)['ready']
    assert chinese_asr.resolve_gap_verifier('zipformer-vi','vi',inspect=lambda n:chinese_asr.inspect_asr(n,tmp_path))[0]=='zipformer-vi'
    assert chinese_asr.resolve_gap_verifier('zipformer-vi','zh')[0]=='none'
    assert 'zipformer-vi' not in chinese_asr.MODELS
    (root/'joiner.int8.onnx').unlink()
    assert not chinese_asr.inspect_asr('zipformer-vi',tmp_path)['ready']

def test_independent_confirmation_and_refusal(tmp_path,monkeypatch):
    p,info=fixture(tmp_path)
    rec=Mock(); rec.create_stream.side_effect=[S(accept_waveform=Mock(),result=S(text=t,timestamps=[.1])) for t in ('sửa đúng','từ khác','lời yếu')]
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda *a:rec)
    monkeypatch.setattr(dsp,'contextual_view',lambda *a,**k:(np.ones(8000,dtype=np.float32)*.1,'raw'))
    pending=[(0,0,500,'sai','sửa đúng',False,None),(1,500,1000,'cũ','mới',False,None),(2,1000,1500,'cũ','lời yếu',True,None)]
    out,details,hints,calls=ic.verify_pending(p,pending,'zipformer-vi',info,'vi')
    assert out=={0:'sửa đúng',1:'',2:''} and details=={1:'unresolved_independent',2:'unresolved_weak_word'}
    assert hints[1]=='từ khác' and calls==3
    assert rec.decode_stream.call_count==3

def test_sensevoice_event_and_geometry():
    x=np.ones(16000,dtype=np.float32)
    assert not ic.valid_text(S(text='你好',event='music'),'sensevoice',x)
    assert not ic.valid_text(S(text='你好',event='speech',timestamps=[1.5]),'sensevoice',x)
    assert ic.valid_text(S(text='你好',event='speech',timestamps=[.2]),'sensevoice',x)=='你好'

def test_two_flank_dsp_preserves_geometry_and_rejects_conflicting_reference():
    t=np.arange(16000)/16000
    noise=.09*np.sin(2*np.pi*330*t)
    speech=.1*np.sin(2*np.pi*1150*t)
    x=(noise+speech).astype(np.float32);l=noise[:6400].astype(np.float32)
    y=dsp.attenuate(x,l,l)
    assert y.shape==x.shape and np.isfinite(y).all() and np.linalg.norm(y-x)>0
    other=(.09*np.sin(2*np.pi*2500*t[:6400])).astype(np.float32)
    assert np.array_equal(dsp.attenuate(x,l,other),x)
    assert np.array_equal(dsp.attenuate(x,l,np.zeros_like(l)),x)

def test_noisy_start_requires_three_sources_and_guard():
    assert dsp.proposed_start([340,550],[(320,850)],[(350,860)],1000,2000,1000,2000)==1240
    assert dsp.proposed_start([340],[(50,850)],[(350,860)],1000,2000,1000,2000)==1000
    assert dsp.proposed_start([340],[],[(350,860)],1000,2000,1000,2000)==1000
    assert dsp.proposed_start([800],[(790,900)],[(800,900)],1000,2000,1000,2000)==1000

def test_worker_routes_second_call_to_independent(tmp_path,monkeypatch):
    from vnvoice import region_asr, model_manager, decoded_audio_cache, region_model_cache
    import shutil
    p,info=fixture(tmp_path)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:info)
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw:shutil.copyfile(src,dst))
    calls=[]
    def transcribe(self,audio,**kw):
        calls.append(len(audio));return iter([S(start=.02,end=.45,text='sửa đúng',words=[],avg_logprob=-.1,no_speech_prob=.01,compression_ratio=1.)]),S(language='vi')
    monkeypatch.setattr(region_asr._LazyRegionModel,'transcribe',transcribe)
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda *a:('zipformer-vi',info,''))
    released=[];monkeypatch.setattr(region_model_cache,'release',lambda:released.append(True))
    def verify(wav,pending,*a,**kw):
        assert released and len(pending)==1
        return {0:'sửa đúng'},{},{0:'sửa đúng'},1
    monkeypatch.setattr(ic,'verify_pending',verify)
    stats={}
    result=region_asr.recognize_cue_regions.__wrapped__(p,[(0,0,500)],'vi','tiny',review_stats=stats,original_texts={0:'sai'},independent_verifier='zipformer-vi')
    assert list(result)==[(0,'sửa đúng')] and len(calls)==1 and stats['independent_calls']==1
