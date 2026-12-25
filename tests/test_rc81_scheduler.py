import threading
import wave
import json
from pathlib import Path
import pytest
from vnvoice import resource_runtime as r, speaker_result_cache as c


def test_wait_cancel():
    cancel=threading.Event(); started=threading.Event(); errors=[]
    def work():
        started.set()
        try:
            with r.model_scope(cancel=cancel): pytest.fail('entered cancelled scope')
        except InterruptedError: errors.append(True)
    with r.MODEL_LOCK:
        t=threading.Thread(target=work); t.start(); assert started.wait(2)
        cancel.set(); t.join(2); assert not t.is_alive()
    assert errors==[True]
    with r.model_scope(): pass


def test_positional_cancel():
    @r.coordinated_model
    def work(cancel=None): pytest.fail('ran cancelled task')
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): work(event)


def test_scope_releases_after_failure():
    with pytest.raises(ValueError):
        with r.model_scope(): raise ValueError('failure')
    result=[]
    def work():
        with r.model_scope(): result.append(1)
    t=threading.Thread(target=work); t.start(); t.join(2)
    assert result==[1]


def fixture_audio(tmp_path, monkeypatch):
    wav=tmp_path/'source.wav'
    with wave.open(str(wav),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\0\0'*16000)
    for name in ('segmentation.onnx','embedding.onnx'): (tmp_path/name).write_bytes(b'model')
    monkeypatch.setattr(c,'version',lambda name:'test')
    return wav


def test_cache_integrity_and_invalidation(tmp_path,monkeypatch):
    wav=fixture_audio(tmp_path,monkeypatch); root=tmp_path/'cache'
    ident=c.identity(wav,tmp_path,0); assert ident
    rows=[[0,800,'Speaker 1',None],[400,1000,'Speaker 2',.8]]
    c.save(root,ident,0,rows); assert c.load(root,ident,0)==rows
    assert c.identity(wav,tmp_path,2)!=ident
    (tmp_path/'embedding_verify.onnx').write_bytes(b'optional'); assert c.identity(wav,tmp_path,0)!=ident
    (tmp_path/'embedding_verify.onnx').unlink(); (tmp_path/'embedding.onnx').write_bytes(b'other'); assert c.identity(wav,tmp_path,0)!=ident
    p=root/ident[0]/'evidence.json'; data=json.loads(p.read_text()); data['rows'][0][2]='bad'; p.write_text(json.dumps(data)); assert c.load(root,ident,0) is None


@pytest.mark.parametrize('rows',[[[0,1001,'A',None]],[[0,800,'A',float('nan')]],[[0,800,'A',None],[0,800,'B',None]],[]])
def test_invalid_rows(rows): assert not c.valid(rows,1000,1)


def test_supervisor_reuses_turns(tmp_path,monkeypatch):
    import shutil
    from vnvoice import speaker_diarization as d, sherpa_models
    wav=fixture_audio(tmp_path,monkeypatch); video=tmp_path/'video.mp4';video.write_bytes(b'source')
    monkeypatch.setattr(d,'engine_ready',lambda _:True)
    monkeypatch.setattr(sherpa_models,'require_models',lambda:tmp_path)
    monkeypatch.setattr(d,'require_executable',lambda _: 'ffmpeg')
    monkeypatch.setenv('VNVOICE_SPEAKER_CACHE',str(tmp_path/'cache'))
    calls=[]
    monkeypatch.setattr(d,'verify_engine',lambda _:calls.append('verify'))
    def guarded(command,**kwargs):
        if command[0]=='ffmpeg': shutil.copyfile(wav,command[-1])
        else:
            calls.append('infer'); req=json.loads(Path(command[-1]).read_text()); Path(req['output']).write_text(json.dumps({'turns':[[0,800,'Speaker 1',None]]}))
    monkeypatch.setattr(d,'_run_guarded',guarded)
    assert d._diarize_once(video,cues=[(0,900)])==d._diarize_once(video,cues=[(0,800)])
    assert calls==['verify','infer']
    d._diarize_once(video,cues=[(0,800)],num_speakers=1)
    assert calls==['verify','infer','verify','infer']
