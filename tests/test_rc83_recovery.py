from dataclasses import asdict
import pytest
from vnvoice.video_tools import Cue
from vnvoice.subtitle_reconstruction import reconstruct_visual,apply_visual_choices
from vnvoice.subtitle_recovery import plan,confirm,apply_recovery


def visual(**kw):
    return dict(dict(start_ms=1000,end_ms=2500,text='我男朋友就在外面',confidence=.96,count=5,review=False),**kw)


def report(rows=None,speech=None):
    return reconstruct_visual(rows if rows is not None else [visual()],speech if speech is not None else [Cue(0,900,'你好'),Cue(2600,3000,'快走')])[1]


def agreed(r):
    p=plan(r); s=[dict(event='speech',reference_text=x['text']) for x in p]; t=[dict(reference_text=x['text']) for x in p]
    checked=confirm(p,s,t)
    return dict(r,recovery_candidates=[x for x in checked if x['accepted']])


def test_gap_requires_selection():
    r=agreed(report()); original=[Cue(**c) for c in r['result']]
    assert len(r['recovery_candidates'])==1
    assert apply_recovery(original,r,[])[0]==original
    out,audit=apply_recovery(original,r,[0]); assert out[1].text=='我男朋友就在外面' and out[1].start_ms==1000
    assert len(audit['recovery_applied'])==1


def test_missing_single_cue_preserves_timing():
    original=[Cue(1200,2200,'男朋友')]; r=agreed(report(speech=original))
    out,_=apply_recovery(original,r,[0]); assert (out[0].start_ms,out[0].end_ms,out[0].text)==(1200,2200,'我男朋友就在外面')


@pytest.mark.parametrize('rows,speech', [([visual(review=True)],[]),([visual(count=1)],[]),([visual(confidence=.6)],[]),([visual(),visual()],[]),([visual()],[Cue(900,1600,'男朋友')]),([visual()],[Cue(1200,1700,'男朋友',speaker='A')]),([visual()],[Cue(1200,1700,'男朋友'),Cue(1800,2200,'其他')])])
def test_reject_unsafe(rows,speech):
    assert not plan(report(rows,speech))


def test_disagreement_and_non_speech():
    p=plan(report()); text=p[0]['text']
    assert not confirm(p,[dict(event='speech',reference_text=text)],[dict(reference_text='我不在外面')])[0]['accepted']
    assert not confirm(p,[dict(event='music',reference_text=text)],[dict(reference_text=text)])[0]['accepted']


def test_budget():
    rows=[visual(start_ms=i*6000,end_ms=i*6000+5000) for i in range(30)]
    p=plan(report(rows,[])); assert len(p)<=16 and sum(x['end_ms']-x['start_ms'] for x in p)<=45000


def test_stale_and_overlap():
    r=agreed(report(speech=[Cue(1200,2200,'男朋友')]))
    with pytest.raises(ValueError): apply_recovery([Cue(1200,2200,'朋友')],r,[0])
    r=agreed(report())
    with pytest.raises(ValueError): apply_recovery([Cue(1000,1800,'其他')],r,[0])


def test_missing_model_skips(monkeypatch):
    from vnvoice import chinese_asr
    from vnvoice.subtitle_recovery import verify
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda *a:('none',None,'missing'))
    r=verify('unused',report()); assert not r['recovery_candidates'] and r['recovery_warnings']


def test_integration(tmp_path,monkeypatch):
    from vnvoice import video_ocr,subtitle_ai,subtitle_recovery
    source=tmp_path/'x.mp4';source.write_bytes(b'x'); path=tmp_path/'audit.json'
    monkeypatch.setattr(video_ocr,'extract_video_ocr',lambda *a,**k:{'rows':[visual()]})
    monkeypatch.setattr(subtitle_ai,'transcribe_video',lambda *a,**k:[Cue(0,900,'你好')])
    monkeypatch.setattr(subtitle_recovery,'verify',lambda source,r,**k:agreed(r))
    result=video_ocr.recognize_visual(source,hybrid=True,fusion_preference='reconstruct',fusion_report=path,recover_missing=True)
    assert len(result['cues'])==1 and len(result['fusion_review']['recovery_candidates'])==1 and path.exists()
