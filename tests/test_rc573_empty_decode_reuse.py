import wave
from test_rc512_exact_decode import run
from test_rc356_deep_recall import Model, wav
from vnvoice.deep_gap_recovery import recover_residual


def test_empty_exact_reuse_retains_unresolved(tmp_path, monkeypatch):
    baseline, old, _ = run(tmp_path, monkeypatch, empty=True, limit=0)
    out, new, budget = run(tmp_path, monkeypatch, empty=True, budget=1)
    assert old == 2 and new == budget == 1
    assert out == baseline == []
    assert out.packed_report['exact_empty_decode_hits'] == 1
    assert out.packed_report['remaining_ms'] == baseline.packed_report['remaining_ms'] == 26000
    assert out.packed_report['deferred'] == 0


def test_empty_changed_input_not_reused(tmp_path, monkeypatch):
    out, calls, _ = run(tmp_path, monkeypatch, empty=True, changed=True)
    assert calls == 2 and out.packed_report['exact_empty_decode_hits'] == 0


def test_deep_checkpoint_precedes_pcm_scan(tmp_path, monkeypatch):
    from vnvoice import deep_gap_recovery as deep
    p = wav(tmp_path/'x.wav'); cp = tmp_path/'cache'
    args = ([(1000,2000)], [], 'zh', dict(beam_size=3,patience=1))
    with wave.open(str(p),'rb') as f:
        first = recover_residual(Model([[]]), f, *args, checkpoint=cp)
    def forbidden(*args):
        raise AssertionError('checkpoint should avoid PCM scan')
    monkeypatch.setattr(deep,'has_pcm_signal',forbidden)
    with wave.open(str(p),'rb') as f:
        second = recover_residual(Model([]), f, *args, checkpoint=cp)
    assert first == second == []
    assert second.deep_report['reused']==1 and second.deep_report['remaining_ms']==1000
