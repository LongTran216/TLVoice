import shutil
import subprocess
import time
import wave
from threading import Event, Timer
import pytest
from vnvoice.track_mix import effective_gains
from vnvoice.task_runtime import TaskCancelled
from vnvoice.timeline_media import cancellable_preview, _run


def test_mute_solo_non_destructive():
    gains={'original_volume':.8,'narration_volume':1.2,'music_gain':.15}
    assert effective_gains(gains,muted=['original_volume'])==dict(original_volume=0,narration_volume=1.2,music_gain=.15)
    assert effective_gains(gains,solo=['music_gain'])==dict(original_volume=0,narration_volume=0,music_gain=.15)
    assert effective_gains(gains,muted=['music_gain'],solo=['music_gain'])==dict.fromkeys(gains,0)
    assert effective_gains(gains)==gains


def test_preview_pre_cancel():
    token=Event(); token.set()
    with pytest.raises(TaskCancelled): cancellable_preview(token,lambda:pytest.fail('ran cancelled job'))


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_active_preview_cancel():
    token=Event(); timer=Timer(.5,token.set); timer.start(); start=time.monotonic()
    try:
        with pytest.raises(TaskCancelled):
            cancellable_preview(token,_run,['-re','-f','lavfi','-i','sine=frequency=440:duration=15','-f','null','-'])
        assert time.monotonic()-start<5
    finally: timer.cancel(); timer.join()


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_muted_mix_silent(tmp_path):
    from vnvoice.audio_mixer import mix_audio
    original=tmp_path/'original.wav'; voice=tmp_path/'voice.wav'; out=tmp_path/'out.wav'
    for path,freq in ((original,220),(voice,440)):
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'sine=frequency={freq}:duration=1',str(path)],check=True)
    mix_audio(original,voice,out,original_gain=0,narration_gain=0,normalize=False)
    with wave.open(str(out),'rb') as w: assert max(w.readframes(w.getnframes()))==0
