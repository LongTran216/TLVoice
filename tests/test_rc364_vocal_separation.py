import shutil
import sys
import threading
import wave
from pathlib import Path
import pytest
from vnvoice import vocal_separation as v
from vnvoice import resource_runtime as rr
from test_rc356_deep_recall import wav, Model, row

@pytest.fixture
def fixture(tmp_path, monkeypatch):
    source=wav(tmp_path/'source.wav'); repo=tmp_path/'repo'; repo.mkdir()
    (repo/'htdemucs.yaml').write_text("models: ['955717e8']")
    (repo/'955717e8-8726e21a.th').write_bytes(b'test checkpoint')
    calls=[]; real=v.run_child
    def run(cmd,cancel,log,env=None,on_progress=None):
        if '-m' in cmd and 'demucs' in cmd:
            calls.append(cmd)
            assert cmd[cmd.index('-d')+1]=='cpu' and cmd[cmd.index('--repo')+1]==str(repo)
            out=Path(cmd[cmd.index('-o')+1])/'htdemucs'/'input'/'vocals.wav'; out.parent.mkdir(parents=True)
            shutil.copyfile(cmd[-1],out) # simulate separation; actual FFmpeg on both sides
            if on_progress: on_progress(50); on_progress(100)
        else: real(cmd,cancel,log,env)
    monkeypatch.setattr(v,'run_child',run)
    monkeypatch.setattr(rr,'memory_snapshot',lambda:None)
    return source,repo,calls


def test_cache_and_corruption(fixture,tmp_path):
    source,repo,calls=fixture; out=tmp_path/'vocal.wav'; cache=tmp_path/'cache'
    kw=dict(python=sys.executable,repo=repo,checkpoint_dir=cache)
    assert v.separate_vocal(source,source,out,**kw) is False
    before=out.read_bytes(); assert len(calls)==1
    assert v.separate_vocal(source,source,out,**kw) is True
    assert out.read_bytes()==before and len(calls)==1
    next((cache/'vocal_cache').glob('*.zip')).write_bytes(b'broken')
    assert v.separate_vocal(source,source,out,**kw) is False and len(calls)==2
    (repo/'955717e8-8726e21a.th').write_bytes(b'new weight')
    assert v.separate_vocal(source,source,out,**kw) is False and len(calls)==3


def test_cancel_and_missing_model(fixture,tmp_path):
    source,repo,calls=fixture; out=tmp_path/'vocal.wav'; stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): v.separate_vocal(source,source,out,python=sys.executable,repo=repo,cancel=stop)
    (repo/'htdemucs.yaml').unlink()
    with pytest.raises(ValueError): v.separate_vocal(source,source,out,python=sys.executable,repo=repo)
    assert not calls and not out.exists()


def test_real_child_failure_and_cancel(tmp_path):
    # Real child process, no model weights required.
    with pytest.raises(RuntimeError,match='failure'):
        v.run_child([sys.executable,'-c',"print('failure'); raise SystemExit(2)"],None,tmp_path/'log')
    stop=threading.Event(); timer=threading.Timer(.3,stop.set); timer.start()
    try:
        with pytest.raises(InterruptedError): v.run_child([sys.executable,'-c','import time; time.sleep(60)'],stop,tmp_path/'log')
    finally: timer.cancel()


def test_pipeline(fixture,tmp_path,monkeypatch):
    from vnvoice import model_manager,region_asr,subtitle_ai
    source,repo,calls=fixture; mp=tmp_path/'whisper'; mp.mkdir(); (mp/'config.json').write_text('{}')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    model=Model([[row(1,2,'唱')]]); model.close=lambda retain:None
    monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:model)
    coverage={}; progress=[]
    args=dict(content_type='music',language='zh',vocal_demucs=(sys.executable,str(repo)),coverage_out=coverage,checkpoint_dir=tmp_path/'cache',progress=lambda a,b,c:progress.append(a/b))
    out=subtitle_ai.transcribe_video.__wrapped__(str(source),**args)
    assert [c.text for c in out]==['唱'] and coverage['lyrics_profile']['source_separation']
    assert progress==sorted(progress) and len(calls)==1
    assert subtitle_ai.transcribe_video.__wrapped__(str(source),**args)==out
    assert coverage['lyrics_profile']['vocal_cache_hit'] and len(calls)==1
    with pytest.raises(ValueError): subtitle_ai.transcribe_video.__wrapped__(str(source),vocal_demucs=args['vocal_demucs'])


def test_length_and_silence(fixture,tmp_path):
    source,repo,calls=fixture
    with pytest.raises(ValueError): v.validate_pcm(source,1)
    with pytest.raises(ValueError): v.validate_pcm(wav(tmp_path/'silent.wav',True),64000)
    with pytest.raises(ValueError): v.separate_vocal(source,source,source,python=sys.executable,repo=repo)


def test_child_reported_progress(tmp_path):
    seen=[]
    v.run_child([sys.executable,'-c',"import sys,time; print('50%|test',flush=True); time.sleep(.2); print('100%|test',flush=True)"],None,tmp_path/'log',on_progress=seen.append)
    assert seen==sorted(seen) and seen[-1]==100


def test_preflight_model_and_ram(fixture,tmp_path,monkeypatch):
    source,repo,calls=fixture
    monkeypatch.setattr(rr,'memory_snapshot',lambda:{'available':1024**3})
    with pytest.raises(RuntimeError,match='RAM'): v.separate_vocal(source,source,tmp_path/'out.wav',python=sys.executable,repo=repo)
    (repo/'htdemucs.yaml').write_text("models: ['different']")
    with pytest.raises(ValueError,match='Cấu hình'): v.model_files(repo)
    assert not calls
