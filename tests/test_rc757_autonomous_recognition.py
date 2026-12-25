import wave
import pytest
from vnvoice.recognition_director import digital_silence
from vnvoice.recovery_stop import covers_current_gaps

@pytest.mark.parametrize('lo,hi,expected',[(0,1,True),(0,2,False),(-1,.5,False),(0,float('nan'),False),(0,float('inf'),False),(.5,.5,False)])
def test_silence_requires_entire_window(tmp_path,lo,hi,expected):
    path=tmp_path/'zero.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes(b'\0\0'*16000)
    with wave.open(str(path),'rb') as f:
        f.setpos(12)
        assert digital_silence(f,lo,hi) is expected
        assert f.tell()==12

@pytest.mark.parametrize('windows,gaps', [([(0,100)],[(100,100)]), ([(0,100)],[(100,0)]), ([(0,100)],[(0,100),(200,100)]), ([(0,100),(-10,0)],[(0,100)]), ([(0,100)],[(0,float('nan'))]), ([(0,100)],[(0,100,200)])])
def test_invalid_coverage_never_stops_recovery(windows,gaps):
    assert not covers_current_gaps(windows,gaps)

def test_valid_coverage_still_stops():
    assert covers_current_gaps([(0,50),(50,100)],[(0,100)])
