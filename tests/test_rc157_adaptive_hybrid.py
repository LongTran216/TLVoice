import numpy as np
import soundfile as sf
import pytest
from vnvoice.video_tools import Cue
from vnvoice.dubbing_reflow import reflow
from vnvoice import subtitle_dubbing as dub


def test_reflow_borrows_gap_without_mutating_cues():
    cues=[Cue(0,500,'a'),Cue(1000,1600,'b'),Cue(1600,2000,'c')]
    revised=reflow(cues,[400,2230,300],2400)
    assert cues[1].start_ms==1000
    assert all(abs(a.start_ms-b.start_ms)<=350 for a,b in zip(cues,revised))
    plan,end=dub.plan_cue_timing(revised,[400,2230,300],2400,alignment_mode='adaptive')
    assert not dub.audit_timeline_conflicts(cues,plan,end)
    assert max(p[2] for p in plan)<=3


def test_reflow_no_change_when_fit_or_impossible():
    cues=[Cue(0,400,'a')]
    assert reflow(cues,[800],400)==cues
    assert reflow(cues,[2000],400)==cues


def test_render_and_review_reflow_real_ffmpeg(tmp_path,monkeypatch):
    import vnvoice.service
    lengths={'a':400,'b':2230,'c':300}
    def fake(text,out,voice=''):
        t=np.arange(lengths[text]*24)/24000
        sf.write(out,.12*np.sin(2*np.pi*180*t),24000,subtype='PCM_16')
    monkeypatch.setattr(vnvoice.service,'synthesize',fake)
    cues=[Cue(0,500,'a'),Cue(1000,1600,'b'),Cue(1600,2000,'c')]
    kw=dict(target_duration_ms=2400,alignment_mode='adaptive')
    review=dub.render_subtitle_dubbing(cues,None,review_only=True,verify_fit=True,**kw)
    audit={}; out=tmp_path/'audio.wav'
    dub.render_subtitle_dubbing(cues,str(out),timing_out=audit,**kw)
    assert sf.info(out).frames==57600
    assert all(r['status']!='review' for r in review['rows'])
    assert [r['shift_ms'] for r in audit['rows']]==[r['shift_ms'] for r in review['rows']]
    assert any(r['shift_ms'] for r in audit['rows'])
    assert max(r['actual_speed'] for r in audit['rows'])<=3
    assert cues[2].start_ms==1600


@pytest.mark.parametrize('accept_first',[False,True])
def test_selective_hybrid(tmp_path,monkeypatch,accept_first):
    from vnvoice import subtitle_recovery as m, chinese_asr, decoded_audio_cache, emotional_dubbing, model_manager
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda name,lang:(name,{'path':str(tmp_path)},None))
    monkeypatch.setattr(chinese_asr,'create_recognizer',lambda name,*a:name)
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda *a,**k:{})
    monkeypatch.setattr(model_manager,'app_root',lambda:tmp_path)
    calls=[]
    def analyse(wav,cues,recognizer,indices,**kw):
        calls.append((recognizer,list(indices)))
        return [dict(row=i+1,event='speech',reference_text=cues[i].text if recognizer=='paraformer-zh' or (accept_first and i==0) else '不同的内容') for i in indices]
    monkeypatch.setattr(emotional_dubbing,'analyse',analyse)
    report=dict(visual_original=[dict(start_ms=i*2000,end_ms=i*2000+1000,text='今天价格很贵',confidence=.99,count=5,review=False) for i in range(2)],result=[])
    source=tmp_path/'source'; source.write_bytes(b'source')
    result=m.verify(source,report)
    assert calls==([('sensevoice',[0,1]),('paraformer-zh',[0])] if accept_first else [('sensevoice',[0,1])])
    assert len(result['recovery_candidates'])==int(accept_first)
    assert len(result['recovery_evidence'])==2
    assert result['recovery_budget']['paraformer_skipped']==2-int(accept_first)
