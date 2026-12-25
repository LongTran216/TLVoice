import os
import shutil
import subprocess
import wave
import pytest
from vnvoice import audio_tools as a
from vnvoice.music_quality import inspect_audio


def test_hardlink(tmp_path):
    source=tmp_path/'in.wav'; source.write_bytes(b'original')
    target=tmp_path/'out.wav'
    try: os.link(source,target)
    except OSError: pytest.skip('hardlinks unavailable')
    with pytest.raises(ValueError):
        with a._staged_audio(target,[source]): pass
    assert target.read_bytes()==source.read_bytes()==b'original'

@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_partial_source(tmp_path):
    source=tmp_path/'source.m4a'; target=tmp_path/'out.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=500:duration=4','-c:a','aac','-movflags','+faststart',str(source)],check=True)
    raw=source.read_bytes(); source.write_bytes(raw[:len(raw)//2]); target.write_bytes(b'old')
    with pytest.raises(RuntimeError):
        with a._staged_audio(target,[source]) as staged:
            a._run_ffmpeg(['-i',source,staged])
    assert target.read_bytes()==b'old'
    assert not list(tmp_path.glob('.vnvoice-audio-*'))


def test_music_signal(tmp_path):
    import numpy as np
    import soundfile as sf
    p=tmp_path/'music.wav'
    x=np.zeros((80000,2),dtype=np.float32); x[:20000,0]=.5; x[0,1]=-1
    sf.write(p,x,48000,subtype='FLOAT')
    r=inspect_audio(p,expected_frames=len(x))
    assert r['frames']==80000 and r['peak_dbfs']==0 and r['clipped_samples']==1 and r['quiet_frame_ratio']==.75
    assert r['rms_dbfs']==round(20*np.log10(np.sqrt(np.mean(x.astype('float64')**2))),2)
