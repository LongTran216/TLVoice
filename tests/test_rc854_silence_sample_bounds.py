import wave
import pytest
from vnvoice.recognition_director import digital_silence

@pytest.mark.parametrize('channels',[1,2])
@pytest.mark.parametrize('edge',[0,3])
def test_fractional_boundaries_preserve_signal(tmp_path,channels,edge):
    p=tmp_path/'edge.wav'
    frames=bytearray(8*channels*2)
    frames[(edge*channels+channels-1)*2]=1
    with wave.open(str(p),'wb') as f:
        f.setparams((channels,2,16000,0,'NONE','')); f.writeframes(frames)
    with wave.open(str(p),'rb') as f:
        f.setpos(5)
        assert not digital_silence(f,.6/16000,3.4/16000)
        assert f.tell()==5
        assert digital_silence(f,1/16000,3/16000)

def test_subsample_interval_and_outside_source(tmp_path):
    p=tmp_path/'zero.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(16))
    with wave.open(str(p),'rb') as f:
        assert digital_silence(f,.1/16000,.2/16000)
        assert not digital_silence(f,0,8.1/16000)
        assert not digital_silence(f,0,1e308)
        assert not digital_silence(f,False,1/16000)

def test_truncated_pcm_never_silent(tmp_path):
    p=tmp_path/'truncated.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32))
    p.write_bytes(p.read_bytes()[:-4])
    with wave.open(str(p),'rb') as f:
        f.setpos(2)
        assert not digital_silence(f,0,16/16000)
        assert f.tell()==2
