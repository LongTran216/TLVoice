import numpy as np
import soundfile as sf
import pytest
from vnvoice import subtitle_dubbing as d, service
from vnvoice.video_tools import Cue

RATE = 24000

@pytest.mark.parametrize('budget,expected', [(0,12000),(1000,11000),(12000,6960)])
def test_tail_exact_prefix(tmp_path,budget,expected):
    pcm=np.r_[np.zeros(1000),np.full(2000,1234),np.zeros(1000),np.full(2000,-1),np.zeros(6000)].astype('int16')
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; sf.write(a,pcm,RATE)
    assert d.trim_conflicting_tail(a,b,budget)==expected
    np.testing.assert_array_equal(sf.read(b if b.exists() else a,dtype='int16')[0],pcm[:expected])
    assert sf.info(a).frames==12000


def test_no_trim_nonzero_tail(tmp_path):
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; sf.write(a,np.ones(12000,dtype='int16'),RATE)
    assert d.trim_conflicting_tail(a,b,4000)==12000 and not b.exists()


def test_cancel(tmp_path):
    from threading import Event
    cancel=Event(); cancel.set()
    with pytest.raises(InterruptedError):
        d.trim_conflicting_tail(tmp_path/'a',tmp_path/'b',4000,cancel=cancel)


def test_review_export_recover_exact_duration(tmp_path,monkeypatch):
    pcm=np.r_[np.zeros(1200),np.full(10800,.15),np.zeros(12000)]
    calls=[]
    def synth(text,output,**kw):
        calls.append(text); sf.write(output,pcm,RATE)
    monkeypatch.setattr(service,'synthesize',synth)
    cues=[Cue(0,750,'one'),Cue(750,1500,'two')]
    target=tmp_path/'out.wav'; kwargs=dict(target_duration_ms=1500,alignment_mode='natural_no_overlap')
    review=d.render_subtitle_dubbing(cues,str(target),review_only=True,verify_fit=True,**kwargs)
    report={}; d.render_subtitle_dubbing(cues,str(target),timing_out=report,**kwargs)
    assert [r['start_ms'] for r in review['rows']]==[0,750]
    assert [r['available_ms'] for r in review['rows']]==[750,750]
    assert [r['status'] for r in review['rows']]==['recovered','recovered']
    for result in (review,report):
        assert result['natural_tail_removed_frames']==12000
        assert [r['tail_removed_ms'] for r in result['rows']]==[250,250]
        assert [r['actual_speed'] for r in result['rows']]==[1,1]
        assert result['natural_tail_trimmed_cues']==2
    actual=sf.read(target,dtype='int16')[0]
    expected=np.tile((pcm[:18000]*32768).astype('int16'),2)
    np.testing.assert_allclose(actual,expected,atol=1)
    assert len(calls)==4 and cues[1].start_ms==750


def test_no_conflict_no_tail_transform(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'synthesize',lambda text,output,**kw: sf.write(output,np.r_[np.full(12000,.2),np.zeros(12000)],RATE))
    def fail(*a,**kw): raise AssertionError('unneeded trim')
    monkeypatch.setattr(d,'trim_conflicting_tail',fail)
    report=d.render_subtitle_dubbing([Cue(0,1000,'one')],str(tmp_path/'x.wav'),target_duration_ms=1500,alignment_mode='natural_no_overlap',review_only=True)
    assert report['natural_tail_trimmed_cues']==0


def test_nonzero_overflow_preserves_existing_output(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'synthesize',lambda text,output,**kw: sf.write(output,np.full(24000,.2),RATE))
    target=tmp_path/'out.wav'; target.write_bytes(b'previous')
    with pytest.raises(ValueError,match='vượt cuối video'):
        d.render_subtitle_dubbing([Cue(0,500,'one')],str(target),target_duration_ms=500,alignment_mode='natural_no_overlap')
    assert target.read_bytes()==b'previous'


def test_reuse_same_padding_budget(tmp_path,monkeypatch):
    monkeypatch.setattr(service,'synthesize',lambda text,output,**kw: sf.write(output,np.r_[np.full(12000,.2),np.zeros(12000)],RATE))
    report=d.render_subtitle_dubbing([Cue(0,750,'same'),Cue(750,1500,'same')],str(tmp_path/'x.wav'),target_duration_ms=1500,alignment_mode='natural_no_overlap',review_only=True)
    assert report['natural_tail_reuses']==1
    assert report['natural_tail_removed_frames']==12000


def test_tail_budget_across_scan_blocks(tmp_path):
    pcm=np.r_[np.arange(1,2500),np.zeros(RATE*12)].astype('int16')
    a,b=tmp_path/'a.wav',tmp_path/'b.wav'; sf.write(a,pcm,RATE)
    expected=2499+960
    assert d.trim_conflicting_tail(a,b,RATE*12)==expected
    np.testing.assert_array_equal(sf.read(b,dtype='int16')[0],pcm[:expected])


def test_partial_recovery_preserves_real_delay(tmp_path,monkeypatch):
    def synth(text,output,**kw):
        pcm=np.r_[np.full(19200,.2),np.zeros(4800)] if text=='one' else np.full(4800,.1)
        sf.write(output,pcm,RATE)
    monkeypatch.setattr(service,'synthesize',synth)
    cues=[Cue(0,500,'one'),Cue(500,1000,'two')]
    out=tmp_path/'x.wav'; kwargs=dict(target_duration_ms=1200,alignment_mode='natural_no_overlap')
    review=d.render_subtitle_dubbing(cues,str(out),review_only=True,verify_fit=True,**kwargs)
    report={}; d.render_subtitle_dubbing(cues,str(out),timing_out=report,**kwargs)
    for result in (review,report):
        assert [r['start_ms'] for r in result['rows']]==[0,840]
        assert [r['actual_speed'] for r in result['rows']]==[1,1]
        assert result['rows'][1]['shift_ms']==340
    assert sf.info(out).frames==28800
