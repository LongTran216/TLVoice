import wave
import threading
import pytest
from vnvoice import speech_map_cache as c

@pytest.fixture
def audio(tmp_path, monkeypatch):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*32000)
    monkeypatch.setattr(c,'runtime_identity',lambda:['test-runtime'])
    return p,tmp_path/'cache'


def test_reuses_map_and_counters(audio):
    p,root=audio; calls=[]; stats={}; report={}
    def scan(*args,acoustic_report=None):
        calls.append(1); acoustic_report['vad_rescue_calls']=2
        return [(10,300),(400,500)],32000
    for i in range(2):
        report.clear()
        assert c.scan_cached(scan,p,{'threshold':.5},checkpoint_dir=root,acoustic_report=report,telemetry=stats)==([(10,300),(400,500)],32000)
        assert report['vad_rescue_calls']==2
    assert calls==[1] and stats['status']=='hit'


def test_identity_and_options_and_pcm_invalidate(audio,monkeypatch):
    p,root=audio;calls=[]
    def scan(*args): calls.append(1);return [],32000
    def run(t): return c.scan_cached(scan,p,{'threshold':t},checkpoint_dir=root)
    run(.5);run(.5);run(.6)
    monkeypatch.setattr(c,'runtime_identity',lambda:['changed']);run(.5)
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x02\x00'*32000)
    run(.5);assert len(calls)==4


def test_corrupt_recomputes(audio):
    p,root=audio;calls=[]
    def scan(*args):calls.append(1);return [(1,2)],32000
    c.scan_cached(scan,p,{},checkpoint_dir=root)
    next(root.rglob('evidence.json')).write_text('{bad')
    assert c.scan_cached(scan,p,{},checkpoint_dir=root)==([(1,2)],32000)
    assert len(calls)==2


def test_cancel_no_publish(audio):
    p,root=audio;event=threading.Event()
    def scan(*args):event.set();return [],32000
    with pytest.raises(InterruptedError):c.scan_cached(scan,p,{},event,checkpoint_dir=root)
    assert not list(root.rglob('evidence.json'))


def test_unknown_runtime_bypass(audio,monkeypatch):
    p,root=audio;monkeypatch.setattr(c,'runtime_identity',lambda:None);calls=[]
    def scan(*args):calls.append(1);return [],32000
    for _ in range(2):c.scan_cached(scan,p,{},checkpoint_dir=root)
    assert len(calls)==2 and not root.exists()


@pytest.mark.parametrize('spans', [[(0,5),(4,8)],[(0,5),(5,8)],[(0,33000)],[(True,4)],[(5,5)]])
def test_invalid_map_not_cached(audio,spans):
    p,root=audio
    c.scan_cached(lambda *a:(spans,32000),p,{},checkpoint_dir=root)
    assert not list(root.rglob('evidence.json'))


def test_cache_hit_cancellation_does_not_scan(audio):
    p,root=audio;event=threading.Event();calls=[]
    def scan(*args):calls.append(1);return [],32000
    c.scan_cached(scan,p,{},checkpoint_dir=root)
    with pytest.raises(InterruptedError):
        c.scan_cached(scan,p,{},event,lambda *a:event.set(),checkpoint_dir=root)
    assert calls==[1]


def test_rescue_mode_and_disable_flag(audio,monkeypatch):
    p,root=audio;calls=[]
    def scan(*args,acoustic_report=None):
        calls.append(acoustic_report is not None); return [],32000
    c.scan_cached(scan,p,{},checkpoint_dir=root)
    c.scan_cached(scan,p,{},checkpoint_dir=root,acoustic_report={})
    c.scan_cached(scan,p,{},checkpoint_dir=root,acoustic_report={})
    monkeypatch.setenv('VNVOICE_DISABLE_VAD_CACHE','1')
    c.scan_cached(scan,p,{},checkpoint_dir=root,acoustic_report={})
    assert calls==[False,True,True]


def test_real_entrypoint_reuses_map_and_primary(tmp_path,monkeypatch):
    import sys
    from types import SimpleNamespace as S
    from vnvoice import subtitle_ai, speech_first, model_manager, asr_runtime, adaptive_asr, production_runtime
    source=tmp_path/'video.mp4';source.write_bytes(b'fake')
    model=tmp_path/'model';model.mkdir();(model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model),'missing':[]})
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*160000)
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    monkeypatch.setattr(c,'runtime_identity',lambda:['fake-runtime'])
    vad=[]; calls=[]
    def scan(*a,**k):vad.append(1);return [(32000,64000)],160000
    monkeypatch.setattr(speech_first,'scan',scan)
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*a,**k:rows)
    class Model:
        def __init__(self,*a,**k):pass
        def transcribe(self,*a,**k):
            calls.append(1)
            return iter([S(start=.5,end=1.5,text='你好',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Model))
    options=dict(language='zh',recognition_mode='speech_first',gap_recovery=False,alignment_mode='fast',checkpoint_dir=tmp_path/'cache')
    a={};b={}
    first=subtitle_ai.transcribe_video(str(source),coverage_out=a,**options)
    second=subtitle_ai.transcribe_video(str(source),coverage_out=b,**options)
    assert first==second and first and vad==[1] and calls==[1]
    assert a['recognition_performance']['speech_map_cache']['status']=='miss'
    assert b['recognition_performance']['speech_map_cache']['status']=='hit'
