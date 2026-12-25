from vnvoice.hybrid_intelligence import boundary_plan, hybrid_evidence
from vnvoice.ocr_timing import refine_rows
from vnvoice.subtitle_reconstruction import reconstruct_visual
from vnvoice.subtitle_recovery import plan
from vnvoice.video_tools import Cue


def row(a,b,text='你好世界',**kw):
    return dict(dict(start_ms=a,end_ms=b,text=text,confidence=.98,count=3,review=False),**kw)


def test_boundary_priority_budget_and_shared():
    rows=[row(1000*i,1000*(i+1)) for i in range(1,20)]
    rows.extend([row(50000,50500,review=True),row(61000,61500,review=True)])
    chosen=boundary_plan(rows,70,2)
    assert chosen==[50000,50500,61000,61500]
    assert boundary_plan([row(0,1000),row(1000,2000)],2)==[1000]


def test_selective_refinement_preserves_unselected_and_resume(tmp_path):
    original=[row(500,1500,'a')]; calls=[]
    def read(start,length,rate):
        calls.append(start)
        for t in range(round(start*1000),round((start+length)*1000),20):
            yield t,'a' if 420<=t<1420 else '',.99
    cp=tmp_path/'cp.json'
    out,stats=refine_rows(original,2,4,read,native_pts=True,selected_boundaries=[500],checkpoint=cp)
    assert out[0]['end_ms']==1500 and stats['refined']==1 and stats['deferred']==1
    assert len(calls)==1
    out2,stats2=refine_rows(original,2,4,read,native_pts=True,selected_boundaries=[500],checkpoint=cp)
    assert out2==out and len(calls)==1 and stats2['resumed']==1
    _,stats3=refine_rows(original,2,4,read,native_pts=True,selected_boundaries=[1500],checkpoint=cp)
    assert stats3['resumed']==0 and len(calls)==2


def test_evidence_does_not_change_speech():
    speech=[Cue(0,1000,'价格是10元'),Cue(1000,2000,'你好世界'),Cue(2000,3000,'没有字幕')]
    rows=[row(0,1000,'价格是20元'),row(1000,2000),row(4000,5000)]
    out,report=reconstruct_visual(rows,speech)
    assert out==speech
    result=hybrid_evidence(report)
    assert result['counts']=={'numeric_conflict':1,'agreement':1,'speech_only':1,'visual_only':1}
    assert result['regions'][0]['needs_review']


def test_weak_and_ambiguous_not_agreement():
    speech=[Cue(0,1000,'你好世界')]
    _,report=reconstruct_visual([row(0,1000,review=True)],speech)
    assert hybrid_evidence(report)['counts']=={'weak_visual':1}
    _,report=reconstruct_visual([row(0,1000),row(0,1000)],speech)
    assert hybrid_evidence(report)['counts']=={'ambiguous':2}


def test_recovery_budget_reports_deferred():
    rows=[row(i*6000,i*6000+5000) for i in range(20)]
    _,report=reconstruct_visual(rows,[]); audit={}
    selected=plan(report,audit=audit)
    assert len(selected)==9 and audit['eligible']==20 and audit['planned_ms']==45000
    assert len(audit['deferred_visual_indices'])==11


def test_adaptive_scan_exact_cache_and_short_subtitle(tmp_path,monkeypatch):
    import numpy as np
    from vnvoice import video_ocr as m
    source=tmp_path/'clip';source.write_bytes(b'x')
    monkeypatch.setattr(m,'probe',lambda _: (4,4,1))
    def frames(source,roi,fps,cancel,**kw):
        assert fps==8
        for i,v in enumerate([0,0,1,1,2,0,0,0]):
            yield i,np.full((4,4),v,dtype=np.uint8)
    monkeypatch.setattr(m,'frames',frames)
    calls=[]
    def reader(img):
        v=int(img[0,0]);calls.append(v);return ({0:'',1:'甲',2:'乙'}[v],.99)
    result=m.extract_video_ocr(source,profile='adaptive',reader=reader)
    assert result['samples']==8 and calls==[0,1,2]
    assert [r['text'] for r in result['rows']]==['甲','乙']
    assert result['rows'][1]['end_ms']-result['rows'][1]['start_ms']==125


def test_legacy_numeric_conflict_does_not_replace():
    from vnvoice.video_ocr import hybrid_match
    speech=[Cue(0,1000,'价格是100元')]
    assert hybrid_match([row(0,1000,'价格是200元')],speech)==(speech,{})


def test_hybrid_report_integration(tmp_path,monkeypatch):
    from vnvoice import video_ocr,subtitle_ai
    source=tmp_path/'a.mp4';source.write_bytes(b'x')
    monkeypatch.setattr(video_ocr,'extract_video_ocr',lambda *a,**k:{'rows':[row(0,1000)]})
    monkeypatch.setattr(subtitle_ai,'transcribe_video',lambda *a,**k:[Cue(0,1000,'你好世界')])
    result=video_ocr.recognize_visual(source,hybrid=True,fusion_preference='reconstruct',fusion_report=tmp_path/'report.json')
    assert result['fusion_review']['hybrid_evidence']['counts']=={'agreement':1}
    import json
    assert json.loads((tmp_path/'report.json').read_text())['hybrid_evidence']['counts']=={'agreement':1}


def test_adaptive_real_ffmpeg(tmp_path):
    import shutil, subprocess, pytest
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('FFmpeg unavailable')
    from vnvoice.video_ocr import recognize_visual
    path=tmp_path/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=320x180:r=24:d=2','-vf',"drawbox=x=40:y=120:w=240:h=30:color=white:t=fill:enable='gte(t,0.42)*lt(t,1.42)'",'-c:v','mpeg4',str(path)],check=True)
    result=recognize_visual(path, fractions=(0,.6,1,.4),profile='adaptive',refine_timing=True,reader=lambda img:('你好世界',.99) if img.max()>100 else ('',0.), checkpoint_dir=tmp_path/'cp')
    assert result['fps']==8 and len(result['cues'])==1
    assert result['timing_refinement']['refined']==2
    assert abs(result['cues'][0].start_ms-458)<=84
    assert abs(result['cues'][0].end_ms-1458)<=84
