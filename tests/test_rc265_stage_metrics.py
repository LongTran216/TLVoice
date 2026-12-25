import shutil
import subprocess
import numpy as np
import pytest
from vnvoice.stage_metrics import StageMetrics
from vnvoice.voice_classifier import analyze_cues


def test_nested_and_failed_stage():
    m = StageMetrics()
    with pytest.raises(ValueError):
        with m.stage('outer'):
            m.call('inner', int, 'invalid')
    s = m.snapshot()
    assert s['stages']['outer']['calls'] == s['stages']['inner']['calls'] == 1
    assert s['stages']['outer']['seconds'] >= s['stages']['inner']['seconds'] >= 0
    assert s['elapsed_seconds'] >= s['stages']['outer']['seconds']
    m.count('hit')
    assert s['counters'] == {}
    assert m.snapshot()['counters'] == {'hit': 1}


def test_real_pcm_and_duplicate_region(tmp_path):
    if not shutil.which('ffmpeg'):
        pytest.skip('FFmpeg unavailable')
    p = tmp_path / 'speech.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=2',str(p)],check=True)
    calls = []
    def classifier(x):
        calls.append(len(x))
        return np.array([.99,.01])
    result = analyze_cues(p, [(0,1000),(0,1000)], classifier=classifier, gate=lambda x:[(0,len(x))])
    assert result[0] == result[1]
    assert len(calls) == 1
    m = result.performance
    assert m['counters'] == {'region_misses':1,'local_region_hits':1}
    assert m['stages']['classifier_call_including_lazy_load']['calls'] == 1
    assert m['stages']['vad_call_including_cache']['calls'] == 1
    assert m['stages']['pcm_prepare']['seconds'] >= 0
