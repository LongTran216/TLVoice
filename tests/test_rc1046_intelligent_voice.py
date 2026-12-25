from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import wave
import pytest
from vnvoice import speech_verification as sv
from vnvoice.dubbing_quality import review_dubbing
from vnvoice.voice_reference_quality import reference_signature
from test_rc139_verification_cache import fake


def wav(path, value=4096):
    with wave.open(str(path), 'wb') as f:
        f.setparams((1, 2, 24000, 0, 'NONE', ''))
        f.writeframes(value.to_bytes(2, 'little', signed=True)*6000)
    return path


@pytest.mark.parametrize('expected,observed', [
    ('Giá -5 đồng', 'Giá 5 đông'),
    ('Mức 1.5% hôm nay', 'Mức 1.5 hôm nai'),
    ('Lúc 12:30 rồi', 'Lúc 12 30 rôi'),
    ('Giá +2.5 và 2.9', 'Gia 2.5 và +2.9'),
])
def test_numeric_notation_with_other_errors(expected, observed):
    row = sv.compare_transcript(expected, observed)
    assert row['cer'] > 0 and row['review']
    assert 'numeric_marker_mismatch' in row['review_reasons']


@pytest.mark.parametrize('expected,observed', [
    ('Giá -5 đồng', 'Giá -5 đông'),
    ('Mức 1.5% hôm nay', 'Mức một phẩy năm phần trăm hôm nay'),
    ('Giá 1.5 đồng', 'Gia 1,5 đồng'),
])
def test_no_new_numeric_false_positive(expected, observed):
    assert 'numeric_marker_mismatch' not in sv.compare_transcript(expected, observed)['review_reasons']


def test_future_audio_change_rejected_before_second_inference(fake):
    first, _, counts = fake
    second = first.with_name('second.wav'); second.write_bytes(b'other')
    def progress(i, n, message):
        if i == 1: second.write_bytes(b'changed future clip')
    with pytest.raises(ValueError, match='Audio đã thay đổi'):
        sv.review_chunks(['Xin chào']*2, [first, second], progress=progress)
    assert counts['calls'] == 1


def test_review_snapshots_mutable_input_lists(fake):
    first, _, counts = fake
    second = first.with_name('second.wav'); second.write_bytes(b'other')
    texts, paths = ['Xin chào']*2, [first, second]
    def progress(i, n, msg):
        if i == 1:
            texts[1] = 'Tạm biệt'; paths[1] = first
    report = sv.review_chunks(texts, paths, progress=progress)
    assert [r['expected'] for r in report['chunks']] == ['Xin chào']*2
    assert report['chunks'][1]['audio_signature'] == list(reference_signature(second))
    assert counts['calls'] == 2


def test_clean_stale_narration_evidence_not_a_pass(tmp_path):
    p = wav(tmp_path/'a.wav')
    row = dict(chunk=1, audio_signature=list(reference_signature(p)), **sv.compare_transcript('Xin chào', 'Xin chào'))
    wav(p, 3000)
    result = sv.retry_reviewed_chunks(['Xin chào'], [p], dict(model='m', chunks=[row]), synthesize=lambda *a: pytest.fail('unexpected TTS'), acceptable=None)
    actual = result['chunks'][0]
    assert actual['review'] and actual['evidence_stale']
    assert actual['retry'] == 'stale evidence; kept current'
    assert not sv.evidence_matches_audio(actual, p)
    assert not sv.select_quality_retries([actual])
    assert row['review'] is False


@pytest.mark.parametrize('mode', ['narration', 'dubbing'])
def test_previously_clean_row_changed_during_retry(tmp_path, monkeypatch, mode):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope', lambda **kw: nullcontext())
    paths = [wav(tmp_path/f'{i}.wav') for i in range(2)]
    texts = ['Xin chào', 'Tạm biệt']
    old = dict(model='m', chunks=[dict(chunk=i+1, audio_signature=list(reference_signature(p)), **sv.compare_transcript(t, t if i==0 else 'x')) for i,(p,t) in enumerate(zip(paths,texts))])
    calls = []
    def synth(text,path,**kw):
        calls.append(text); wav(path, 5000); wav(paths[0], 3000)
    def reviewer(texts, paths, **kw):
        if len(texts)==2: return old
        return dict(model='m',chunks=[dict(chunk=1,audio_signature=list(reference_signature(paths[0])),**sv.compare_transcript(texts[0], texts[0]))])
    if mode == 'narration':
        report = sv.retry_reviewed_chunks(texts,paths,old,synthesize=synth,acceptable=lambda p:True,reviewer=reviewer)
    else:
        output, report = review_dubbing([SimpleNamespace(text=t) for t in texts],paths,['v','v'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda p:None,retry=True,reviewer=reviewer)
        assert output[0] == paths[0]
    assert calls == ['Tạm biệt']
    assert report['chunks'][0]['review'] and report['chunks'][0]['evidence_stale']
    assert report['chunks'][1]['retry']=='accepted'
    assert not old['chunks'][0]['review']


@pytest.mark.parametrize('mode', ['narration','dubbing'])
def test_lower_cer_retry_cannot_hide_numeric_loss(tmp_path, monkeypatch, mode):
    monkeypatch.setattr('vnvoice.resource_runtime.model_scope', lambda **kw:nullcontext())
    p = wav(tmp_path/'a.wav'); original = p.read_bytes()
    text = 'Giá -5 đồng'; old= dict(model='m',chunks=[dict(chunk=1,**sv.compare_transcript(text,'x'))])
    new= dict(model='m',chunks=[dict(chunk=1,**sv.compare_transcript(text,'Giá 5 đông'))])
    def synth(text,path,**kw): wav(path, 5000)
    if mode=='narration':
        report = sv.retry_reviewed_chunks([text],[p],old,synthesize=synth,acceptable=lambda q:True,reviewer=lambda *a,**kw:new)
    else:
        reports=iter([old,new]); output,report = review_dubbing([SimpleNamespace(text=text)],[p],['v'],tmp_path,synthesize=synth,normalize=lambda a,b:b.write_bytes(a.read_bytes()),validate=lambda q:None,retry=True,reviewer=lambda *a,**kw:next(reports))
        assert output==[p]
    assert p.read_bytes()==original
    assert report['chunks'][0]['retry']=='kept original'
    assert 'lexical' in report['chunks'][0]['retry_guard']


def test_dubbing_clean_stale_initial_evidence(tmp_path):
    p=wav(tmp_path/'a.wav'); text='Xin chào'
    def reviewer(*a,**kw):
        wav(p,3000)
        return dict(model='m',chunks=[dict(chunk=1,**sv.compare_transcript(text,text))])
    out, report=review_dubbing([SimpleNamespace(text=text)],[p],['v'],tmp_path,synthesize=lambda *a:pytest.fail('unexpected synthesis'),normalize=None,validate=None,retry=True,reviewer=reviewer)
    assert out==[p] and report['chunks'][0]['evidence_stale'] and report['chunks'][0]['review']
