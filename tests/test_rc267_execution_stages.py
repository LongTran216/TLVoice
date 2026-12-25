import numpy as np
import soundfile as sf
from vnvoice.stage_report import recognition_stages, dubbing_stages, stage_text


def test_recognition_metrics_allowlist():
    result = recognition_stages({'stage_seconds': {'prepare': .5, 'primary': 2, 'bad': 9, 'recovery': float('nan')}, 'whisper_calls': 2, 'whisper_inference_seconds': 1, 'whisper_model_loads': 0, 'text': 'secret'})
    assert set(result['stages']) == {'prepare', 'primary', 'whisper_inference'}
    assert result['stages']['whisper_inference']['calls'] == 2
    assert 'secret' not in str(result)
    assert 'whisper_model_loads: 0' in stage_text(result)


def test_invalid_and_counter_only():
    assert recognition_stages(None) == dubbing_stages(None) == {}
    assert recognition_stages({'whisper_calls': True}) == {}
    assert 'base_cache_hits: 3' in stage_text(dubbing_stages({'base_cache_hits': 3, 'rows': [{'text': 'secret'}]}))


def test_dubbing_phases_and_output(tmp_path, monkeypatch):
    from vnvoice import service, subtitle_dubbing
    from vnvoice.video_tools import Cue
    monkeypatch.setattr(service, 'synthesize', lambda text, out, voice='': sf.write(out, np.full(2400, .2), 24000))
    out = tmp_path/'out.wav'
    report = {}
    subtitle_dubbing.render_subtitle_dubbing([Cue(0,500,'same'), Cue(1000,1500,'same')], str(out), target_duration_ms=2000, timing_out=report)
    assert sf.info(out).frames == 48000
    assert report['synthesized_cues'] == 1 and report['base_task_reuses'] == 1
    assert set(dubbing_stages(report)['stages']) == {'prepare','synthesis_and_cache','timing_and_review','fit_mix_publish'}
    assert all(v >= 0 for v in report['stage_seconds'].values())
