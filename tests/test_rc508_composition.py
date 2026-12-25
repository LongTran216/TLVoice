import numpy as np
import soundfile as sf
import pytest
from vnvoice import service
from vnvoice.subtitle_dubbing import render_subtitle_dubbing
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('start,second,expected_scan', [(2000,.75,0),(500,.75,36000),(500,-.75,36000),(1000,.75,0)])
def test_off_mode_exact_mix(tmp_path,monkeypatch,start,second,expected_scan):
    def fake(text,output,**kwargs):
        sf.write(output,np.full(24000,.75 if text=='one' else second),24000,subtype='PCM_16')
    monkeypatch.setattr(service,'synthesize',fake)
    out=tmp_path/'mix.wav'; report={}
    render_subtitle_dubbing([Cue(0,1000,'one'),Cue(start,start+1000,'two')],str(out),target_duration_ms=4000,alignment_mode='off',timing_out=report)
    expected=np.zeros(96000,np.float32)
    expected[:24000]+=.75
    offset=start*24
    expected[offset:offset+24000]+=second
    peak=float(np.max(np.abs(expected)))
    expected*=min(1.,.98/peak)
    ref=tmp_path/'ref.wav'; sf.write(ref,expected,24000,subtype='PCM_16')
    assert np.array_equal(sf.read(out,dtype='int16')[0],sf.read(ref,dtype='int16')[0])
    assert report['mix_peak_rescan_frames']==expected_scan
