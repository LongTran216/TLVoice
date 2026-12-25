import numpy as np
import soundfile as sf
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_dubbing import trim_digital_padding, timing_conflicts, render_subtitle_dubbing
from vnvoice.cue_alignment import linked_source_cues, propose_small_overlap_repairs, TimingProposal

def test_exact_padding_only(tmp_path):
    x=np.r_[np.zeros(10000),np.ones(20000),np.zeros(3000),np.ones(100),np.zeros(10000)].astype('int16')
    src=tmp_path/'a.wav'; dst=tmp_path/'b.wav'; sf.write(src,x,24000)
    n=trim_digital_padding(src,dst)
    y,_=sf.read(dst,dtype='int16')
    assert n==len(y)==23100+1920
    assert np.array_equal(y[960:-960],x[10000:-10000])

def test_link_and_overlap():
    a=[Cue(0,1100,'你好'),Cue(1000,2000,'世界')]
    b=[Cue(0,1100,'Xin chào'),Cue(1000,2000,'Thế giới')]
    assert linked_source_cues(b,b,a)==a
    assert linked_source_cues([Cue(0,1100,'Sửa')]+b[1:],b,a) is None
    assert propose_small_overlap_repairs(b)==[TimingProposal(0,0,1000)]
    assert not propose_small_overlap_repairs(b,{0})
    assert not propose_small_overlap_repairs([Cue(0,1300,'a'),b[1]])

def test_multiple_conflicts():
    assert len(timing_conflicts([Cue(0,500,'a'),Cue(500,1000,'b')],[1000,900],1000,1.3))==2

def test_reported_case_recover(tmp_path,monkeypatch):
    import vnvoice.service
    from vnvoice import subtitle_dubbing as d
    def synth(text,out,voice=''):
        t=np.arange(24000*3.5)/24000
        sf.write(out,np.r_[np.zeros(6840),.2*np.sin(t*2*np.pi*220),np.zeros(6840)],24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    # Preserve original digital padding for the 1x normalization; actual FFmpeg for fitting.
    original=d.run_audio_filter
    def filt(src,dst,tempo,rate,cancel=None):
        if tempo==1:
            import shutil;shutil.copyfile(src,dst)
        else: original(src,dst,tempo,rate,cancel)
    monkeypatch.setattr(d,'run_audio_filter',filt)
    out=render_subtitle_dubbing([Cue(0,2910,'a')],str(tmp_path/'out.wav'),target_duration_ms=2910,alignment_mode='safe')
    assert sf.info(out).frames==69840

def test_no_padding_preserve_old(tmp_path,monkeypatch):
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(97680,.2),24000))
    out=tmp_path/'out.wav';out.write_bytes(b'old')
    with pytest.raises(ValueError,match='chỉ cho phép'):
        render_subtitle_dubbing([Cue(0,2910,'a')],str(out),target_duration_ms=2910,alignment_mode='safe')
    assert out.read_bytes()==b'old'

def test_measured_review_without_export_and_cache(tmp_path,monkeypatch):
    import vnvoice.service
    calls=[]
    def synth(text,out,voice=''):
        calls.append(text)
        if text=='recover':
            t=np.arange(84000)/24000
            sf.write(out,np.r_[np.zeros(6840),.2*np.sin(t*2*np.pi*220),np.zeros(6840)],24000)
        else: sf.write(out,np.full(97680,.2),24000)
    monkeypatch.setattr(vnvoice.service,'synthesize',synth)
    cues=[Cue(2910,5820,'blocked'),Cue(0,2910,'recover')]
    out=tmp_path/'out.wav'; cache=tmp_path/'cache'
    report=render_subtitle_dubbing(cues,str(out),target_duration_ms=5820,alignment_mode='safe',checkpoint_dir=cache,review_only=True)
    assert not out.exists() and report['estimated_fit']
    assert [(r['row'],r['status']) for r in report['rows']]==[(1,'review'),(2,'recovered')]
    assert report['rows'][1]['required_speed']<=1.3
    assert len(calls)==2
    report2=render_subtitle_dubbing(cues,str(out),target_duration_ms=5820,alignment_mode='safe',checkpoint_dir=cache,review_only=True)
    assert report2['rows']==report['rows'] and len(calls)==2
    assert report['synthesized_cues']==2 and report2['synthesized_cues']==0
    assert report2['base_cache_hits']==2

def test_source_link_roundtrip_and_refresh(tmp_path):
    from vnvoice.cue_alignment import make_source_link,valid_source_link,update_source_link,encode_source_link,decode_source_link,propose
    from vnvoice.vietnamese_alignment import AlignedWord as W
    source=tmp_path/'movie.mp4';source.write_bytes(b'original')
    original=[Cue(0,2000,'你好世界')]
    translated=[Cue(0,2000,'Xin chào thế giới')]
    link=make_source_link(source,translated,original,'zh')
    data=encode_source_link(link,source,translated)
    restored=decode_source_link(data,source,translated)
    assert restored[4]=='zh'
    assert propose(valid_source_link(restored,source,translated),[W('你好',300,700),W('世界',750,1200)])==[TimingProposal(0,300,1200)]
    updated=[Cue(300,1200,'Xin chào thế giới',speaker='Nam')]
    refreshed=update_source_link(restored,source,translated,updated)
    assert valid_source_link(refreshed,source,updated)[0].text=='你好世界'
    assert valid_source_link(refreshed,source,updated)[0].start_ms==300
    assert valid_source_link(restored,source,[Cue(0,2000,'Khác')]) is None
    with pytest.raises(ValueError): make_source_link(source,updated,original,'zh')
    source.write_bytes(b'new source data')
    assert valid_source_link(refreshed,source,updated) is None
    assert decode_source_link(data,source,translated) is None

def test_actual_fit_failures_aggregate(tmp_path,monkeypatch):
    from vnvoice import subtitle_dubbing as d
    import vnvoice.service
    monkeypatch.setattr(vnvoice.service,'synthesize',lambda text,out,voice='':sf.write(out,np.full(31200,.2),24000))
    monkeypatch.setattr(d,'run_audio_filter',lambda src,dst,tempo,rate,cancel=None:sf.write(dst,np.full(31200,.2),rate))
    target=tmp_path/'old.wav';target.write_bytes(b'old')
    with pytest.raises(ValueError,match='Câu 1.*Câu 2'):
        render_subtitle_dubbing([Cue(0,1000,'a'),Cue(1000,2000,'b')],str(target),target_duration_ms=2000,alignment_mode='safe')
    assert target.read_bytes()==b'old'
