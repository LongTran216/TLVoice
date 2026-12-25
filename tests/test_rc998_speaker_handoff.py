import json
import shutil
import threading
import wave
from pathlib import Path

import pytest
from vnvoice import resource_runtime as r, region_model_cache as whisper
from vnvoice import rapid_model_cache as ocr, speaker_diarization as d
from vnvoice import speaker_result_cache as result_cache, sherpa_models


@pytest.mark.parametrize('cache,task', [(whisper,'recognize_region'), (ocr,'preview_ocr')])
def test_speaker_cache_hit_preserves_warm_engine_then_miss_releases(cache, task, monkeypatch, tmp_path):
    memory = {'available': 8*2**30, 'total': 16*2**30}
    for module in (r, whisper, ocr):
        monkeypatch.setattr(module, 'memory_snapshot', lambda: memory)
    monkeypatch.setattr(r, '_profile', 'balanced')
    monkeypatch.setattr(r, '_has_loaded_tts', lambda: False)
    model_dir=tmp_path/'models'; model_dir.mkdir()
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx','segmentation.onnx','embedding.onnx'):
        (model_dir/name).write_bytes(b'model')
    wav = tmp_path/'audio.wav'
    with wave.open(str(wav),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed'))
        w.writeframes(b'\0\0'*16000)
    video = tmp_path/'video.mp4'; video.write_bytes(b'source')
    monkeypatch.setattr(result_cache,'version',lambda _: 'test')
    monkeypatch.setattr(d,'engine_ready',lambda _: True)
    monkeypatch.setattr(sherpa_models,'require_models',lambda:model_dir)
    monkeypatch.setattr(d,'require_executable',lambda _: 'ffmpeg')
    monkeypatch.setattr(d,'verify_engine',lambda _: None)
    monkeypatch.setenv('VNVOICE_SPEAKER_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_SPEAKER_CACHE',raising=False)
    ident = result_cache.identity(wav,model_dir,0,split_clusters=False)
    result_cache.save(tmp_path/'cache'/'results',ident,0,[[0,800,'Speaker 1',None]])
    calls=[]
    def guarded(command,**kwargs):
        if command[0]=='ffmpeg': shutil.copyfile(wav,command[-1])
        else:
            assert not cache.status()['cached']
            calls.append('infer')
            req=json.loads(Path(command[-1]).read_text())
            Path(req['output']).write_text(json.dumps({'turns':[[0,800,'Speaker 1',None]]}))
    monkeypatch.setattr(d,'_run_guarded',guarded)
    loads=[]
    def factory(*a,**k): loads.append(1); return object()
    def acquire(): return cache.acquire(factory,model_dir,2)[0] if cache is whisper else cache.acquire(model_dir,2,factory)
    whisper.release(); ocr.release()
    try:
        with r._local_model_scope(task=task): first=acquire()
        stamp=cache._entry[2]
        assert d.diarize_video(video,cues=[(0,900)],split_clusters=False)==[d.SpeakerTurn(0,800,'Speaker 1')]
        assert calls==[] and cache.status()['cached'] and cache._entry[2]==stamp
        with r._local_model_scope(task=task): assert acquire() is first
        assert len(loads)==1
        d.diarize_video(video,cues=[(0,900)],num_speakers=1,split_clusters=False)
        assert calls==['infer'] and not cache.status()['cached']
        with r._local_model_scope(task=task): assert acquire() is not first
        assert len(loads)==2
    finally: whisper.release(); ocr.release()


def test_cancelled_handoff_does_not_release(monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda: {'available':8*2**30})
    calls=[]
    monkeypatch.setattr(whisper,'reclaim',lambda force=False: calls.append(force))
    monkeypatch.setattr(r,'_has_loaded_tts',lambda:False)
    event=threading.Event()
    with r._local_model_scope(task='diarize_video',defer_handoff=True):
        event.set()
        with pytest.raises(InterruptedError): r.activate_speaker_handoff(event)
    assert calls==[False]


def test_nested_tts_protected(monkeypatch):
    monkeypatch.setattr(r,'memory_snapshot',lambda: {'available':8*2**30})
    with r._local_model_scope(task='TTS'):
        with pytest.raises(RuntimeError,match='đang hoạt động'):
            d.diarize_video('unused',cues=[(0,900)])


def test_idle_tts_kept_on_cache_hit_released_on_handoff(monkeypatch):
    from vnvoice import production_runtime
    monkeypatch.setattr(r,'memory_snapshot',lambda: {'available':8*2**30,'total':16*2**30})
    monkeypatch.setattr(r,'_profile','balanced')
    ready=[True]
    releases=[]
    monkeypatch.setattr(r,'_has_loaded_tts',lambda: ready[0])
    def release():
        ready[0]=False
        releases.append(1)
    monkeypatch.setattr(production_runtime,'release_tts',release)
    with r._local_model_scope(task='diarize_video',defer_handoff=True):
        assert ready[0]
    assert ready[0] and not releases
    with r._local_model_scope(task='diarize_video',defer_handoff=True):
        r.activate_speaker_handoff()
        assert not ready[0]
    assert releases==[1]
