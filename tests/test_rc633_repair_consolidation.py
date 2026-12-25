from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import threading
import wave
import pytest
from vnvoice.speech_verification import compare_transcript, retry_reviewed_chunks
from vnvoice.dubbing_quality import review_dubbing


def wav(path):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,24000,0,'NONE','')); f.writeframes(b'\x00\x10'*6000)


def report(observed):
    return dict(model='m', chunks=[dict(chunk=1, **compare_transcript('Xin chào bạn', observed))])


@pytest.mark.parametrize('mode',['narration','dubbing'])
def test_skip_second_asr_when_original_changes(tmp_path, monkeypatch, mode):
    p=tmp_path/'original.wav'; wav(p)
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    calls=[]
    def synth(text, path, **kw):
        wav(path); p.write_bytes(p.read_bytes()+b'changed'); calls.append('tts')
    def review(*a,**kw):
        calls.append('asr'); return report('x')
    if mode=='narration':
        r=retry_reviewed_chunks(['Xin chào bạn'],[p],report('x'),synthesize=synth,acceptable=lambda q:True,reviewer=review)
        assert calls==['tts']
    else:
        out,r=review_dubbing([SimpleNamespace(text='Xin chào bạn')],[p],['v'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=review)
        assert calls==['asr','tts'] and out==[p]
    assert r['chunks'][0]['retry']=='audio changed; kept current'
    assert list(tmp_path.iterdir())==[p]


@pytest.mark.parametrize('outcome',['accepted','rejected','cancel','invalid_report'])
def test_dubbing_candidate_lifecycle(tmp_path,outcome):
    p=tmp_path/'original.wav'; wav(p); original=p.read_bytes(); cancel=threading.Event(); calls=[]
    def review(texts,paths,**kw):
        calls.append(1)
        if len(calls)==1: return report('x')
        if outcome=='cancel': cancel.set()
        if outcome=='invalid_report': return dict(model='m',chunks=[])
        return report('x' if outcome=='rejected' else 'Xin chào bạn')
    def run():
        return review_dubbing([SimpleNamespace(text='Xin chào bạn')],[p],['v'],tmp_path,synthesize=lambda t,q,**kw:wav(q),normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=review,cancel=cancel)
    if outcome in ('cancel','invalid_report'):
        with pytest.raises((InterruptedError,ValueError)): run()
    else:
        out,r=run()
        assert r['chunks'][0]['retry']==('accepted' if outcome=='accepted' else 'kept original')
        assert out[0].is_file()
    assert p.read_bytes()==original
    assert len(list(tmp_path.iterdir()))==(2 if outcome=='accepted' else 1)


def test_invalid_original_report_does_not_generate(tmp_path):
    p=tmp_path/'original.wav'; wav(p)
    r=report('x'); r['chunks'][0]['observed']=None
    with pytest.raises(ValueError):
        retry_reviewed_chunks(['Xin chào bạn'],[p],r,synthesize=lambda *a:pytest.fail('TTS'),acceptable=lambda q:True)
