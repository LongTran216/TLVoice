import threading
import wave
import shutil
import pytest
from vnvoice.asr_runtime import phase_progress, extract_audio


def test_phase_monotonic():
    events=[]
    report=phase_progress(lambda *a: events.append(a),100,750)
    for done in [0,5,3,10,20,float('nan')]: report(done,10,'ASR')
    assert [e[0] for e in events]==[100,425,425,750,750]
    assert all(e[1]==1000 for e in events)


def test_cancel_before_extraction(tmp_path):
    event=threading.Event(); event.set()
    with pytest.raises(InterruptedError): extract_audio(tmp_path/'missing',tmp_path/'out.wav',event)
    assert not (tmp_path/'out.wav').exists()


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg absent')
def test_real_extraction(tmp_path):
    src=tmp_path/'src.wav'; dst=tmp_path/'dst.wav'
    with wave.open(str(src),'wb') as f:
        f.setparams((2,2,8000,0,'NONE','')); f.writeframes(bytes(3200))
    extract_audio(src,dst)
    with wave.open(str(dst),'rb') as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate())==(1,2,16000)
        assert f.getnframes()==1600
