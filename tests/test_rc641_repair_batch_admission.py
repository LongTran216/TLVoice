from contextlib import contextmanager
from types import SimpleNamespace
import wave
import pytest
from vnvoice.speech_verification import compare_transcript, retry_reviewed_chunks
from vnvoice.dubbing_quality import review_dubbing

@pytest.mark.parametrize('mode',['dubbing','narration'])
def test_batch_admission(tmp_path,monkeypatch,mode):
    events=[]
    @contextmanager
    def scope(**kw):
        events.append('enter'); yield; events.append('exit')
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',scope)
    texts=['Xin chào bạn','Chúc một ngày tốt lành']
    def wav(p):
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,24000,0,'NONE',''));f.writeframes(b'\x00\x10'*6000)
    paths=[tmp_path/f'{i}.wav' for i in range(2)]
    for p in paths: wav(p)
    old=dict(model='m',chunks=[dict(chunk=i+1,**compare_transcript(t,'x')) for i,t in enumerate(texts)])
    new=dict(model='m',chunks=[dict(chunk=i+1,**compare_transcript(t,t)) for i,t in enumerate(texts)])
    def synth(t,p,**kw): events.append('tts');wav(p)
    def review(*a,**kw):
        events.append('asr');return old if events==['asr'] else new
    if mode=='dubbing':
        _,r=review_dubbing([SimpleNamespace(text=t) for t in texts],paths,['a','b'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda p:None,retry=True,reviewer=review)
        assert events==['asr','enter','tts','tts','exit','asr']
    else:
        r=retry_reviewed_chunks(texts,paths,old,synthesize=synth,acceptable=lambda p:True,reviewer=review)
        assert events==['enter','tts','tts','exit','asr']
    assert all(row['retry']=='accepted' for row in r['chunks'])

@pytest.mark.parametrize('mode',['dubbing','narration'])
def test_no_admission_when_clean(tmp_path,monkeypatch,mode):
    p=tmp_path/'a.wav';p.write_bytes(b'x');t='Xin chào'
    r=dict(model='m',chunks=[dict(chunk=1,**compare_transcript(t,t))])
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:pytest.fail('unneeded admission'))
    if mode=='dubbing':
        review_dubbing([SimpleNamespace(text=t)],[p],['a'],tmp_path,synthesize=None,normalize=None,validate=None,retry=True,reviewer=lambda *a,**kw:r)
    else:
        retry_reviewed_chunks([t],[p],r,synthesize=None,acceptable=None)
