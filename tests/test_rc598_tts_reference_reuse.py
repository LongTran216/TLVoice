import sys
import types
import numpy as np
import soundfile as sf
import pytest
from vnvoice import engine, tts_idle, resource_runtime as r


@pytest.fixture
def fake(monkeypatch, tmp_path):
    state = dict(encodes=0, file_calls=0, voice_calls=0, mutate=False, invalid=False)
    ref = tmp_path/'ref.wav'
    ref.write_bytes(b'reference')
    class SDK:
        def __init__(self, **kwargs): pass
        def encode_reference(self, path, denoise=True):
            assert denoise
            state['encodes'] += 1
            return np.ones(192, dtype='float32'), np.arange(4, dtype='int64') if not state['invalid'] else None
        def infer(self, text, **kwargs):
            if isinstance(kwargs.get('voice'), dict):
                state['voice_calls'] += 1
                assert kwargs['voice']['speaker_emb'][0] == 1
                kwargs['voice']['speaker_emb'][0] = 0
                assert 'ref_audio' not in kwargs
            elif kwargs.get('ref_audio'):
                state['file_calls'] += 1
            if state['mutate']:
                ref.write_bytes(b'new contents')
            return np.full(800, .1, dtype='float32')
        def save(self, audio, path): sf.write(path, audio, 8000)
    monkeypatch.setitem(sys.modules, 'vieneu', types.SimpleNamespace(Vieneu=SDK))
    monkeypatch.setattr(engine, 'supports_reference_reuse', lambda sdk: True)
    monkeypatch.setattr(r, 'memory_snapshot', lambda: {'available': 10*2**30, 'total':16*2**30})
    monkeypatch.delenv('VNVOICE_TTS_REF_REUSE', raising=False)
    yield state, ref, tmp_path/'out.wav'
    with r.MODEL_LOCK: tts_idle.release()


def test_default_unchanged(fake):
    s, ref, out = fake
    e = engine.VieNeuEngine()
    for _ in range(3): e.synthesize('text', str(out), reference_audio=str(ref))
    assert (s['file_calls'], s['encodes'], s['voice_calls']) == (3,0,0)


def test_experimental_reuse_and_mutation_protection(fake):
    s, ref, out = fake
    e = engine.VieNeuEngine(reference_reuse=True)
    for _ in range(3): e.synthesize('text', str(out), reference_audio=str(ref))
    assert (s['file_calls'], s['encodes'], s['voice_calls']) == (0,1,3)
    assert e.performance_status()['reference_hits'] == 2
    assert e.performance_status()['reference_encodes'] == 1
    ref.write_bytes(b'replaced contents')
    e.synthesize('text', str(out), reference_audio=str(ref))
    assert s['encodes'] == 2
    with r.MODEL_LOCK: tts_idle.release(e)
    assert not e._reference_cache and not e._reference_capable
    e.synthesize('text', str(out), reference_audio=str(ref))
    assert s['encodes'] == 3


def test_changed_source_never_publishes(fake):
    s, ref, out = fake
    e = engine.VieNeuEngine(reference_reuse=True)
    out.write_bytes(b'previous')
    s['mutate'] = True
    with pytest.raises(RuntimeError, match='Mẫu giọng thay đổi'):
        e.synthesize('text', str(out), reference_audio=str(ref))
    assert out.read_bytes() == b'previous' and not e.ready and not e._reference_cache


def test_unexpected_encoding_falls_back(fake):
    s, ref, out = fake
    e = engine.VieNeuEngine(reference_reuse=True)
    s['invalid'] = True
    e.synthesize('text', str(out), reference_audio=str(ref))
    assert s['file_calls'] == 1 and not e._reference_cache


def test_unsupported_backend_preserves_original(fake, monkeypatch):
    s, ref, out = fake
    monkeypatch.setattr(engine, 'supports_reference_reuse', lambda sdk: False)
    e = engine.VieNeuEngine(reference_reuse=True)
    e.synthesize('text', str(out), reference_audio=str(ref))
    assert s['file_calls'] == 1 and s['encodes'] == 0


def test_lru_bound(fake):
    s, ref, out = fake
    e = engine.VieNeuEngine(reference_reuse=True)
    for i in range(17):
        path = ref.with_name(f'ref{i}.wav'); path.write_bytes(b'sample')
        e.synthesize('text', str(out), reference_audio=str(path))
    assert len(e._reference_cache) == 16
    e.synthesize('text', str(out), reference_audio=str(ref.with_name('ref0.wav')))
    assert s['encodes'] == 18


def test_benchmark_compares_and_reports_actual_threads(fake):
    from vnvoice.tts_benchmark import compare_reference
    s, ref, out = fake
    result = compare_reference(reference=str(ref), repeats=3, threads=1, warmup=True)
    assert result['experimental_supported']
    assert sum(row['reference_hits'] for row in result['experimental']['runs']) == 2
    assert sum(row['reference_encodes'] for row in result['experimental']['runs']) == 1
    assert result['baseline']['actual_threads'] == result['experimental']['actual_threads'] == [1]
    assert s['file_calls'] == 3 and s['voice_calls'] == 3


def test_only_audited_sdk(monkeypatch):
    import importlib.metadata
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: '3.8.5')
    cls = type('V3TurboVieNeuTTS', (), {'__module__':'vieneu.v3turbo', 'backend':'onnx','encode_reference':lambda self:None})
    assert engine.supports_reference_reuse(cls())
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: '3.8.6')
    assert not engine.supports_reference_reuse(cls())


def test_natural_avoids_fragment_resynthesis(tmp_path, monkeypatch):
    from vnvoice import service, subtitle_dubbing as d
    from vnvoice.video_tools import Cue
    text = 'Xin chào, chúng ta đi thôi!'
    calls = []
    def synth(t, out, **kw):
        calls.append(t)
        sf.write(out, np.full(72000 if t == text else 12000, .2), 24000)
    monkeypatch.setattr(service, 'synthesize', synth)
    cues = [Cue(0, 900, text), Cue(1000, 1800, 'Tạm biệt.')]
    natural = d.render_subtitle_dubbing(cues, str(tmp_path/'n.wav'), target_duration_ms=5000,
                                       alignment_mode='natural_no_overlap', review_only=True, verify_fit=True)
    natural_calls = len(calls)
    calls.clear()
    adaptive = d.render_subtitle_dubbing(cues, str(tmp_path/'a.wav'), target_duration_ms=5000,
                                         alignment_mode='adaptive', review_only=True, verify_fit=True)
    assert natural_calls == 2 and len(calls) > natural_calls
    assert natural['rows'][0]['audio_ms'] == 3000
    assert natural['rows'][0]['actual_speed'] == 1
    assert natural['rows'][1]['start_ms'] == 3000
    assert adaptive['rows'][0]['clause_recovery'] == 'shorter'
