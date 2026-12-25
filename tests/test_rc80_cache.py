import wave
import threading
import pytest
from vnvoice import asr_runtime,runtime_diagnostics
from vnvoice.decoded_audio_cache import prepare_audio
from vnvoice.asr_evidence_cache import evidence
from vnvoice.video_tools import Cue

@pytest.fixture
def setup(tmp_path,monkeypatch):
    src=tmp_path/'video';src.write_bytes(b'video'); exe=tmp_path/'ffmpeg';exe.write_bytes(b'exe')
    monkeypatch.setattr(runtime_diagnostics,'require_executable',lambda n: str(exe))
    calls=[]
    def decode(source,target,cancel=None):
        calls.append(1)
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000))
        return dict(recovered=False,duration_seconds=1)
    monkeypatch.setattr(asr_runtime,'extract_audio',decode)
    return src,tmp_path/'out.wav',tmp_path/'cache',calls,exe

def test_pcm_hit_and_changes(setup):
    src,out,cache,calls,exe=setup
    def run(): return prepare_audio(src,out,checkpoint_dir=cache)
    run(); assert run()['cache_hit']; assert len(calls)==1
    src.write_bytes(b'other'); run(); assert len(calls)==2
    exe.write_bytes(b'new exe'); run(); assert len(calls)==3

def test_pcm_corrupt_and_disabled(setup):
    src,out,cache,calls,_=setup
    prepare_audio(src,out,checkpoint_dir=cache)
    next(cache.rglob('*.zip')).write_bytes(b'corrupt')
    prepare_audio(src,out,checkpoint_dir=cache);assert len(calls)==2
    prepare_audio(src,out);assert len(calls)==3

def test_pcm_cancel(setup):
    src,out,cache,calls,_=setup
    ev=threading.Event();ev.set()
    with pytest.raises(InterruptedError):prepare_audio(src,out,checkpoint_dir=cache,cancel=ev)
    assert not calls

def test_evidence(tmp_path):
    wav=tmp_path/'a';wav.write_bytes(b'wav'); model=tmp_path/'m';model.write_bytes(b'model'); calls=[]
    def compute():calls.append(1);return [dict(row=1,reference_text='你好',event='speech')]
    def run(text='你好'):return evidence(wav,[Cue(0,1000,text)],[0],'sensevoice','zh',model,compute,checkpoint_dir=tmp_path/'cache')
    assert run()==run();assert len(calls)==1
    next((tmp_path/'cache').rglob('evidence.json')).write_text('{}');run();assert len(calls)==2
    run('他好');assert len(calls)==3
    model.write_bytes(b'new');run();assert len(calls)==4

def test_recovered_audio_not_cached(setup,monkeypatch):
    src,out,cache,calls,_=setup
    decode=asr_runtime.extract_audio
    def recovered(*a,**kw):
        report=decode(*a,**kw);report['recovered']=True;return report
    monkeypatch.setattr(asr_runtime,'extract_audio',recovered)
    for _ in range(2):prepare_audio(src,out,checkpoint_dir=cache)
    assert len(calls)==2 and not list(cache.rglob('*.zip'))

def test_real_ffmpeg_cache(tmp_path,monkeypatch):
    import shutil
    if not shutil.which('ffmpeg'):pytest.skip('FFmpeg absent')
    src=tmp_path/'source.wav';out=tmp_path/'out.wav';cache=tmp_path/'cache'
    with wave.open(str(src),'wb') as f:
        f.setparams((2,2,8000,0,'NONE',''));f.writeframes(bytes(32000))
    prepare_audio(src,out,checkpoint_dir=cache);expected=out.read_bytes();out.unlink()
    def fail(*a,**kw):raise AssertionError('Cache hit should not decode')
    monkeypatch.setattr(asr_runtime,'extract_audio',fail)
    assert prepare_audio(src,out,checkpoint_dir=cache)['cache_hit']
    assert out.read_bytes()==expected

def test_consensus_cache_entry(tmp_path,monkeypatch):
    from types import SimpleNamespace as S
    from vnvoice import chinese_asr,emotional_dubbing
    from vnvoice.asr_consensus import apply_consensus
    wav=tmp_path/'wav';wav.write_bytes(b'wav')
    models={n:tmp_path/n for n in ('sensevoice','paraformer-zh')}
    for n,p in models.items():p.write_bytes(n.encode())
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda n,l:(n,{'path':str(models[n])},''))
    calls=[]
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda n,*a:calls.append(n) or n)
    monkeypatch.setattr(emotional_dubbing,'analyse',lambda w,c,r,**kw:[dict(row=i+1,reference_text='萧炎来到这里',event='speech') for i in kw['indices']])
    raw=[S(start=0.,end=2.,text='萧言来到这里',words=[],avg_logprob=-1.5,no_speech_prob=.1)]
    report=tmp_path/'report.json';cache=tmp_path/'cache'
    for _ in range(2):assert apply_consensus(wav,raw,'zh',report,checkpoint_dir=cache)[0].text=='萧炎来到这里'
    assert calls==['sensevoice','paraformer-zh']
    models['sensevoice'].write_bytes(b'new model')
    assert apply_consensus(wav,raw,'zh',report,checkpoint_dir=cache)[0].text=='萧炎来到这里'
    assert calls==['sensevoice','paraformer-zh','sensevoice']
