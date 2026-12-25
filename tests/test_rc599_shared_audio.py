from pathlib import Path
import pytest
from vnvoice import service, pipeline, narration_content_cache as cache
from test_rc162_document_production import fake_tts

@pytest.fixture
def enabled(tmp_path, fake_tts, monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1')
    monkeypatch.setenv('VNVOICE_TTS_SHARED_AUDIO','1')
    monkeypatch.setattr(cache,'local_model_profile',lambda:'model-a')
    monkeypatch.setattr(service,'PROJECT_DIR',tmp_path/'projects')
    monkeypatch.setattr(service,'get_voice',lambda *a:None)
    monkeypatch.setattr(service,'add_job',lambda *a:None)
    monkeypatch.setattr('vnvoice.voice_reference_quality.inspect_reference',lambda *a,**k:{'invalid_samples':0,'peak_dbfs':-20})
    return fake_tts

def test_single_to_long_and_speed(tmp_path, enabled):
    service.synthesize('Xin chào.',str(tmp_path/'single.wav'))
    report=[]
    for speed in (1.,1.2):
        pipeline.synthesize_long('Xin chào.',str(tmp_path/f'long{speed}.wav'),speed=speed,shared_audio=True,performance_callback=report.append)
    assert len(enabled)==1
    assert [r['content_cache_hits'] for r in report]==[1,0]
    assert report[1]['reused_chunks']==1

def test_long_to_single_and_force(tmp_path, enabled):
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'long.wav'),shared_audio=True)
    service.synthesize('Xin chào.',str(tmp_path/'single.wav'))
    assert len(enabled)==1
    with service.shared_audio_policy(False):
        service.synthesize('Xin chào.',str(tmp_path/'forced.wav'))
    assert len(enabled)==2
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'forcedlong.wav'),shared_audio=True,regenerate_chunks=[1])
    assert len(enabled)==3

def test_no_offline_no_reuse(tmp_path, enabled, monkeypatch):
    monkeypatch.delenv('HF_HUB_OFFLINE')
    for i in range(2): service.synthesize('Xin chào.',str(tmp_path/f'{i}.wav'))
    assert len(enabled)==2

def test_inventory_changes(tmp_path, enabled, monkeypatch):
    service.synthesize('Xin chào.',str(tmp_path/'a.wav'))
    monkeypatch.setattr(cache,'local_model_profile',lambda:'model-b')
    service.synthesize('Xin chào.',str(tmp_path/'b.wav'))
    assert len(enabled)==2

def test_inventory_bound_on_long(tmp_path, enabled, monkeypatch):
    from vnvoice.engine import _expected_inventory
    original=service.engine.synthesize
    def synth(*a,**k):
        assert _expected_inventory.get()=='model-a'
        return original(*a,**k)
    monkeypatch.setattr(service.engine,'synthesize',synth)
    pipeline.synthesize_long('Xin chào.',str(tmp_path/'a.wav'),shared_audio=True)

def test_dubbing_reuses_raw_after_speed_change(tmp_path, enabled, monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice.video_tools import Cue
    from vnvoice.subtitle_dubbing import render_subtitle_dubbing
    def synth(text, path, **kw):
        enabled.append(text)
        sf.write(path,np.full(24000,.15,dtype='float32'),24000)
    monkeypatch.setattr(service.engine,'synthesize',synth)
    service.synthesize('Xin chào.',str(tmp_path/'single.wav'))
    cues=[Cue(0,1500,'Xin chào.')]
    for speed in (1.,1.2):
        report={}
        render_subtitle_dubbing(cues,str(tmp_path/f'dub{speed}.wav'),speed=speed,target_duration_ms=2000,alignment_mode='natural_no_overlap',timing_out=report)
        assert report['shared_audio_hits']==1 and report['synthesized_cues']==0
    assert len(enabled)==1
    report={}
    render_subtitle_dubbing(cues,str(tmp_path/'forced.wav'),target_duration_ms=2000,alignment_mode='natural_no_overlap',checkpoint_dir=tmp_path/'dubcache',cue_ids=['a'*32],regenerate_rows=[0],timing_out=report)
    assert len(enabled)==2 and report['shared_audio_hits']==0

def test_changed_model_during_synthesis_keeps_output(tmp_path, enabled, monkeypatch):
    target=tmp_path/'existing.wav'; target.write_bytes(b'previous')
    original=service.engine.synthesize
    def synth(*a,**k):
        original(*a,**k)
        monkeypatch.setattr(cache,'local_model_profile',lambda:'changed')
    monkeypatch.setattr(service.engine,'synthesize',synth)
    with pytest.raises(RuntimeError,match='Hồ sơ model'):
        service.synthesize('Xin chào.',str(target))
    assert target.read_bytes()==b'previous'
