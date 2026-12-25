import wave
import numpy as np
from vnvoice.recovery_policy import rank_evidence_groups
from vnvoice.music_subtitles import review_music_regions
from test_rc356_deep_recall import Model,row,wav


def test_advisory_order_preserves_quiet_and_tonal(tmp_path):
    t=np.arange(16000)/16000
    audio=np.concatenate([.3*np.sin(2*np.pi*7300*t),.001*np.sin(2*np.pi*440*t)])
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes((audio*32767).astype('<i2').tobytes())
    groups=[(0,1000,[(0,1000)]),(1000,2000,[(1000,2000)])]
    with wave.open(str(p),'rb') as f:
        assert rank_evidence_groups(groups,f,music=True)==groups[::-1]


def test_filtered_music_grouped(tmp_path):
    p=wav(tmp_path/'a.wav'); regions=[(1000,1500),(2000,2500),(3000,3500)]
    m=Model([[],[row(.7,1.,'a'),row(1.7,2.,'b'),row(2.7,3.,'c')]])
    with wave.open(str(p),'rb') as f:
        out=review_music_regions(m,f,regions,'zh',{'beam_size':5,'patience':1},mode='balanced',enhance=True)
    assert len(m.calls)==2 and out.deep_report['alternate_calls']==1
    assert [c.text for c in out]==['a','b','c']
