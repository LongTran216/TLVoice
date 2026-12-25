from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import pytest
from vnvoice.speech_verification import compare_transcript, retry_reviewed_chunks
from vnvoice.voice_reference_quality import reference_signature
from vnvoice.dubbing_quality import review_dubbing
from vnvoice.narration_quality import review_narration
from test_rc166_narration_quality import wav


def test_stale_report_skips_retry(tmp_path, monkeypatch):
    p=tmp_path/'old.wav'; p.write_bytes(b'old')
    row=dict(chunk=1,audio_signature=list(reference_signature(p)),**compare_transcript('abc','x'))
    p.write_bytes(b'new audio')
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:pytest.fail('unnecessary TTS'))
    out=retry_reviewed_chunks(['abc'],[p],dict(model='m',chunks=[row]),synthesize=None,acceptable=None)
    assert out['chunks'][0]['retry']=='stale evidence; kept current'
    assert p.read_bytes()==b'new audio'


def test_accepted_stamp_tracks_committed_audio(tmp_path, monkeypatch):
    p=tmp_path/'old.wav'; p.write_bytes(b'old')
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    def review(texts,paths,**kw):
        return dict(model='m',chunks=[dict(chunk=1,audio_signature=list(reference_signature(paths[0])),**compare_transcript('abc','abc'))])
    out=retry_reviewed_chunks(['abc'],[p],dict(model='m',chunks=[dict(chunk=1,**compare_transcript('abc','x'))]),synthesize=lambda t,q:q.write_bytes(b'new'),acceptable=lambda q:True,reviewer=review)
    assert out['chunks'][0]['audio_signature']==list(reference_signature(p))


def test_stale_full_review_rejected(tmp_path):
    p=wav(tmp_path/'a.wav',.1); text='Một câu văn rất dài cần kiểm tra.'
    row=dict(chunk=1,audio_signature=list(reference_signature(p)),**compare_transcript(text,'x'))
    Path(p).touch()
    with pytest.raises(ValueError,match='không khớp'):
        review_narration([text],[p],selective_asr=True,transcript_report=dict(model='m',chunks=[row]))


@pytest.mark.parametrize('which',['original','candidate'])
def test_dubbing_changed_during_second_review(tmp_path,which):
    p=Path(wav(tmp_path/'old.wav',1)); calls=[]
    def review(texts,paths,**kw):
        calls.append(1)
        if len(calls)==2:
            target=p if which=='original' else Path(paths[0]); target.touch()
        return dict(model='m',chunks=[dict(chunk=1,**compare_transcript('abc','x' if len(calls)==1 else 'abc'))])
    def normalize(raw,candidate): candidate.write_bytes(p.read_bytes())
    output,report=review_dubbing([SimpleNamespace(text='abc')],[p],['voice'],tmp_path,synthesize=lambda *a,**kw:None,normalize=normalize,validate=lambda p:None,retry=True,reviewer=review)
    assert output==[p]
    assert report['chunks'][0]['retry']=='audio changed; kept current'


from test_rc162_document_production import fake_tts

def test_pipeline_rejects_silent_retry_even_without_signal_option(tmp_path, monkeypatch, fake_tts):
    import wave
    import json
    from vnvoice import pipeline, service
    text='Xin chào các bạn.'
    calls=[]
    def synth(t,path,**kw):
        calls.append(t)
        with wave.open(str(path),'wb') as f:
            f.setparams((1,2,8000,0,'NONE',''))
            f.writeframes((b'\x00\x10' if len(calls)==1 else b'\x00\x00')*800)
    monkeypatch.setattr(service.engine,'synthesize',synth)
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    reviews=[]
    def review(texts,paths,**kw):
        reviews.append(1)
        return dict(model='m',chunks=[dict(chunk=1,**compare_transcript(text,'x'))])
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',review)
    pipeline.synthesize_long(text,str(tmp_path/'out.wav'),verify_signal=False,verify_transcript=True,retry_transcript=True)
    assert len(calls)==2 and len(reviews)==1
    report=json.loads(next(pipeline.PROJECT_DIR.glob('*/transcript-review.json')).read_text())
    assert report['chunks'][0]['retry']=='invalid audio'
