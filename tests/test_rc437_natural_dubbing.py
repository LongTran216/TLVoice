import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import plan_cue_timing, render_subtitle_dubbing


def test_natural_keeps_order_and_gaps():
    cues=[Cue(0,500,'one'),Cue(500,900,'two'),Cue(2500,2900,'three')]
    assert plan_cue_timing(cues,[1000,1000,400],3000,alignment_mode='natural_no_overlap')==([(0,1000,1.),(1000,1000,1.),(2500,400,1.)],3000)
    assert cues[1].start_ms==500


def test_natural_rejects_overflow():
    with pytest.raises(ValueError,match='vượt cuối video'):
        plan_cue_timing([Cue(0,500,'one'),Cue(500,900,'two')],[1000,1000],1500,alignment_mode='natural_no_overlap')


def test_natural_render_and_review(tmp_path,monkeypatch):
    import numpy as np
    import soundfile as sf
    from vnvoice import service
    def fake(text,output,voice=''):
        sf.write(output,np.full(24000,.1 if text=='one' else .2,dtype='float32'),24000)
        return output
    monkeypatch.setattr(service,'synthesize',fake)
    cues=[Cue(0,500,'one'),Cue(500,900,'two')]
    output=tmp_path/'out.wav'; report={}
    kwargs=dict(target_duration_ms=2200,alignment_mode='natural_no_overlap')
    review=render_subtitle_dubbing(cues,str(output),review_only=True,verify_fit=True,**kwargs)
    render_subtitle_dubbing(cues,str(output),timing_out=report,**kwargs)
    audio,rate=sf.read(output)
    assert len(audio)==52800
    assert np.allclose(audio[:24000],.1,atol=.001)
    assert np.allclose(audio[24000:48000],.2,atol=.001)
    assert np.allclose(audio[48000:],0)
    assert [r['start_ms'] for r in review['rows']]==[0,1000]
    assert [r['start_ms'] for r in report['rows']]==[0,1000]
    assert all(r['actual_speed']==1 for r in report['rows'])
    before=output.read_bytes()
    with pytest.raises(ValueError):
        render_subtitle_dubbing(cues,str(output),target_duration_ms=1500,alignment_mode='natural_no_overlap')
    assert output.read_bytes()==before
    blocked=render_subtitle_dubbing(cues,str(output),target_duration_ms=1500,alignment_mode='natural_no_overlap',review_only=True)
    assert blocked['rows'][1]['status']=='review'
