import pytest
from test_rc598_tts_reference_reuse import fake
from vnvoice import tts_benchmark as bench


def test_alternating_references(fake):
    state, ref, out = fake
    second = ref.with_name('second.wav'); second.write_bytes(b'other')
    report = bench.compare_reference(references=[str(ref), str(second)], repeats=3, warmup=True, threads=1)
    assert report['warm_comparable']
    exp = report['experimental']
    assert exp['reference_count'] == 2
    assert [r['reference_case'] for r in exp['runs']] == [0,1,0,1,0,1]
    assert exp['per_reference'] == [dict(reference_case=i,runs=3,hits=2,encodes=1) for i in range(2)]
    assert state['encodes']==2 and state['voice_calls']==6 and state['file_calls']==6


def test_duplicate_reference_rejected(fake):
    _, ref, _ = fake
    with pytest.raises(ValueError, match='trùng'):
        bench.benchmark(references=[str(ref),str(ref)])


def test_conflicting_reference_arguments(fake):
    _, ref, _ = fake
    with pytest.raises(ValueError):
        bench.benchmark(reference=str(ref),references=[str(ref)])


def test_dubbing_voice_work(tmp_path, monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice import service, subtitle_dubbing as d
    from vnvoice.video_tools import Cue
    def synth(t, out, **kw):
        sf.write(out, np.full(2400, .2), 24000)
    monkeypatch.setattr(service, 'synthesize', synth)
    cues = [Cue(0,1000,'Xin chào'), Cue(1000,2000,'Tạm biệt')]
    cues[0].speaker='A'; cues[1].speaker='B'
    report=d.render_subtitle_dubbing(cues,str(tmp_path/'out.wav'),voice_map={'A':'one','B':'two'},review_only=True,target_duration_ms=3000)
    assert report['selected_voice_count']==2
    assert {k:v['requests'] for k,v in report['voice_work'].items()}=={'one':1,'two':1}
