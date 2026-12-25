import pytest
import numpy as np
import soundfile as sf
from vnvoice import subtitle_dubbing as d
from vnvoice.video_tools import Cue

@pytest.mark.parametrize('length',[float('nan'),float('inf'),-1,0])
def test_invalid_duration(length):
    with pytest.raises(ValueError): d.plan_cue_timing([Cue(0,1000,'a')],[length],1000)

def test_shared_preference():
    assert d.preferred_tempo(1000,1500,1000,0,1,1.3)==1
    assert d.preferred_tempo(1200,1500,1000,0,1,1.3)==1.2
    assert d.preferred_tempo(1600,1000,1000,0,1.6,3)==1.6

def test_zero_tail_sample_authority():
    row={'start_ms':100,'actual_speed':1.2,'fitted_ms':1010}
    d.measured_span(row,Cue(100,1100,'a'),24240,24000,24000,2400,verified=True,base_speed=1.1)
    assert row['timing_authority']['dubbing']['end_ms']==1100
    assert row['timing_authority']['sample_span']['end_frame']==26400
    assert row['combined_filter_speed']==1.32

def test_review_export_agree(tmp_path,monkeypatch):
    import vnvoice.service
    def synth(text,path,voice=''):
        t=np.arange(26400 if text=='a' else 12000)/24000
        sf.write(path,.2*np.sin(2*np.pi*200*t),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    cues=[Cue(100,1000,'a'),Cue(1100,2000,'b')]
    kwargs=dict(target_duration_ms=2500,alignment_mode='adaptive',checkpoint_dir=tmp_path/'cache')
    report=d.render_subtitle_dubbing(cues,'',review_only=True,verify_fit=True,**kwargs)
    audit={}; out=tmp_path/'out.wav'
    d.render_subtitle_dubbing(cues,str(out),timing_out=audit,**kwargs)
    assert sf.info(out).frames==60000
    for a,b in zip(report['rows'],audit['rows']):
        assert a['timing_authority']['sample_span']==b['timing_authority']['sample_span']
        assert a['actual_speed']==b['actual_speed']
    a,b=[r['timing_authority']['sample_span'] for r in audit['rows']]
    assert a['end_frame']<=b['start_frame']

def test_reflow_before_destructive_pause_recovery(tmp_path,monkeypatch):
    import vnvoice.service
    lengths={'a':400,'b':800,'c':300}
    def synth(text,path,voice=''):
        t=np.arange(lengths[text]*24)/24000
        sf.write(path,.2*np.sin(2*np.pi*200*t),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    monkeypatch.setattr(d,'trim_digital_padding',lambda *a:pytest.fail('avoidable trim'))
    monkeypatch.setattr(d,'compress_digital_pauses',lambda *a:pytest.fail('avoidable compression'))
    cues=[Cue(0,500,'a'),Cue(1000,1600,'b'),Cue(1600,2000,'c')]
    # A small timing adjustment makes the original speech fit at <=1.3x.
    report=d.render_subtitle_dubbing(cues,'',target_duration_ms=2400,alignment_mode='adaptive',review_only=True)
    assert max(r['required_speed'] for r in report['rows'])<=1.3
    assert any(r['shift_ms'] for r in report['rows'])
