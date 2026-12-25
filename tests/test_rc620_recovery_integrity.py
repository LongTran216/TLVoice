from pathlib import Path
from contextlib import nullcontext
import pytest
from vnvoice.speech_verification import retry_reviewed_chunks, compare_transcript
from vnvoice.narration_quality import review_narration
from test_rc166_narration_quality import wav

@pytest.mark.parametrize('which',['original','candidate'])
def test_changed_audio_not_committed(tmp_path, monkeypatch, which):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope',lambda **kw:nullcontext())
    p=tmp_path/'a.wav'; p.write_bytes(b'old')
    def reviewer(texts,paths,**kw):
        (p if which=='original' else Path(paths[0])).write_bytes(b'changed')
        return dict(model='m',chunks=[dict(chunk=1,**compare_transcript('abc','abc'))])
    r=retry_reviewed_chunks(['abc'],[p],dict(model='m',chunks=[dict(chunk=1,**compare_transcript('abc','x'))]),synthesize=lambda t,q:q.write_bytes(b'new'),acceptable=lambda q:True,reviewer=reviewer)
    assert p.read_bytes()==(b'changed' if which=='original' else b'old')
    assert r['chunks'][0]['retry']=='audio changed; kept current'
    assert not list(tmp_path.glob('tts-retry-*'))

@pytest.mark.parametrize('bad',[dict(chunk=2),dict(cer=float('nan')),dict(cer=-1),dict(expected='wrong')])
def test_selective_invalid_mapping(tmp_path,monkeypatch,bad):
    p=wav(tmp_path/'a.wav',.1)
    row=dict(chunk=1,cer=.5,review=True); row.update(bad)
    monkeypatch.setattr('vnvoice.speech_verification.review_chunks',lambda *a,**kw:dict(model='m',chunks=[row]))
    with pytest.raises(RuntimeError):review_narration(['Một câu văn rất dài cần kiểm tra.'],[p],selective_asr=True)
