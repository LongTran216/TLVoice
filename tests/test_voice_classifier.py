import numpy as np
import pytest
from vnvoice.voice_classifier import classify_region, analyze_cues, UNKNOWN, LABELS
import subprocess
import shutil


def test_independent_voice_votes():
    audio=np.full(64000,3000,dtype=np.int16)
    assert classify_region(audio,0,2000,lambda x: np.array([.95,.05]))[0]==LABELS[0]
    assert classify_region(audio,2000,4000,lambda x: np.array([.05,.95]))[0]==LABELS[1]
    assert classify_region(audio,0,2000,lambda x: np.array([.55,.45]))[0]==UNKNOWN


def test_silence_and_short():
    assert classify_region(np.zeros(32000,dtype=np.int16),0,2000,lambda x: pytest.fail('silence'))[0]==UNKNOWN
    assert classify_region(np.ones(32000,dtype=np.int16),0,100,lambda x: pytest.fail('short'))[0]==UNKNOWN


def test_conflict():
    votes=iter([np.array([.99,.01]),np.array([.01,.99])])
    assert classify_region(np.full(64000,3000,dtype=np.int16),0,4000,lambda x: next(votes))[0]==UNKNOWN


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg missing')
def test_decode_once(tmp_path):
    p=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=4',str(p)],check=True)
    progress=[]
    results=analyze_cues(p,[(0,1000),(1000,2000)],classifier=lambda x: np.array([.9,.1]),progress=lambda *a: progress.append(a))
    assert [r[0] for r in results]==[LABELS[0]]*2
    assert progress[-1][:2]==(2,2)


def test_speech_gate_excludes_non_speech():
    audio=np.full(32000,3000,dtype=np.int16)
    seen=[]
    def predict(x):
        seen.append(len(x)); return np.array([.95,.05])
    assert classify_region(audio,0,2000,predict,gate=lambda x: [(0,8000),(16000,24000)])[0]==LABELS[0]
    assert seen==[8000,8000]
    assert classify_region(audio,0,2000,predict,gate=lambda x: [])[0]==UNKNOWN
    assert seen==[8000,8000]


def test_gate_clamps_overlapping_spans():
    from vnvoice.voice_classifier import speech_only
    x=np.arange(16000,dtype=np.float32)
    np.testing.assert_array_equal(speech_only(x,lambda x:[(8000,20000),(-10,10000)]),x)
