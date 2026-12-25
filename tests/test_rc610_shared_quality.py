import pytest
import soundfile as sf
import numpy as np
from vnvoice.narration_quality import review_narration
from vnvoice.speech_verification import compare_transcript
from vnvoice.video_tools import Cue
from vnvoice.dubbing_quality import review_dubbing
from test_rc162_document_production import fake_tts


def test_reuse_full_review(tmp_path, monkeypatch):
    p=tmp_path/'short.wav'; sf.write(p,np.ones(800)*.1,8000)
    text='Một câu đọc rất dài bất thường.'
    row=dict(chunk=1,**compare_transcript(text,'sai'))
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',lambda *a,**kw:pytest.fail('duplicate ASR'))
    result=review_narration([text],[p],selective_asr=True,transcript_report=dict(model='m',chunks=[row]))
    assert result['asr_reused_full_review']==1 and result['asr_inference_calls']==0
    assert result['chunks'][0]['asr']==row


def test_reject_wrong_evidence(tmp_path):
    p=tmp_path/'short.wav';sf.write(p,np.ones(800)*.1,8000)
    with pytest.raises(ValueError,match='không khớp'):
        review_narration(['Một câu đọc rất dài bất thường.'],[p],selective_asr=True,transcript_report=dict(model='m',chunks=[dict(chunk=1,**compare_transcript('other','other'))]))


def test_pipeline_combined_review(tmp_path, fake_tts, monkeypatch):
    from vnvoice import pipeline
    import json
    calls=[]
    def review(texts,paths,**kw):
        calls.append(texts)
        return dict(model='m',chunks=[dict(chunk=i+1,**compare_transcript(t,t)) for i,t in enumerate(texts)])
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',review)
    monkeypatch.setattr('vnvoice.voice_reference_quality.inspect_reference',lambda *a,**kw:dict(invalid_samples=0,peak_dbfs=-20))
    pipeline.synthesize_long('Một câu đọc rất dài bất thường.',str(tmp_path/'output.wav'),verify_transcript=True,selective_asr=True)
    assert len(calls)==1
    report=json.loads(next(pipeline.PROJECT_DIR.glob('*/narration-quality.json')).read_text())
    assert report['asr_reused_full_review']==1


def test_dubbing_reject_non_text_report(tmp_path):
    with pytest.raises(ValueError,match='không hợp lệ'):
        review_dubbing([Cue(0,1000,'abc')],[tmp_path/'a.wav'],[''],tmp_path,synthesize=None,normalize=None,validate=None,reviewer=lambda *a,**kw:dict(model='m',chunks=[dict(chunk=1,cer=.1,observed=None)]))

from test_rc139_verification_cache import fake

def test_changed_during_asr_rejected(fake, monkeypatch):
    import sys
    from types import SimpleNamespace
    from vnvoice.speech_verification import review_chunks
    audio,model,counts=fake
    def transcribe(self,*a,**kw):
        audio.write_bytes(b'modified while recognizing')
        return iter([SimpleNamespace(text='Xin chào')]),None
    monkeypatch.setattr(sys.modules['faster_whisper'].WhisperModel,'transcribe',transcribe)
    with pytest.raises(ValueError,match='thay đổi'):
        review_chunks(['Xin chào'],[audio])
