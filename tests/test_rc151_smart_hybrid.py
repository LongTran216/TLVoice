from types import SimpleNamespace as S
import pytest
from vnvoice.smart_hybrid import corroborated
from vnvoice.inference_director import InferenceDirector, BudgetExhausted
from test_rc121_coverage import row, Model
from test_rc149_pipeline_recovery import make_pcm, run


def visual(**kw):
    return dict(dict(start_ms=1000,end_ms=2000,text='今天价格100元',confidence=.98,count=4,review=False),**kw)


def weak():
    r=row(1,2,'今天价格100元',-.7)
    r.words=[S(probability=.2),S(probability=.25)]
    return r


def test_corroboration_preserves_existing_text_and_avoids_retry(tmp_path):
    r=weak(); m=Model([])
    out,report=run(m,make_pcm(tmp_path),[r],[(16000,32000)],visual_evidence=[visual()])
    assert out==[r] and m.calls==0 and len(report['visual_corroborated'])==1


@pytest.mark.parametrize('v',[visual(text='今天价格200元'),visual(confidence=.9),visual(review=True),visual(count=2),visual(start_ms=1400)])
def test_conflict_or_weak_ocr_does_not_waive_retry(v):
    assert not corroborated(weak(),[v])


def test_no_waiver_for_hard_asr_warning_or_ambiguous_overlap():
    r=weak(); r.no_speech_prob=.8
    assert not corroborated(r,[visual()])
    assert not corroborated(weak(),[visual(),visual()])


def test_smart_grid_with_moving_background(tmp_path,monkeypatch):
    import numpy as np
    from vnvoice import video_ocr as m
    source=tmp_path/'source';source.write_bytes(b'x')
    monkeypatch.setattr(m,'probe',lambda _: (64,64,3))
    def frames(source,roi,fps,cancel):
        for i in range(3*fps):
            img=np.full((64,64),30,dtype=np.uint8)
            img[0,0]=i
            img[1,1]=180 if i>=fps else 60
            yield i,img
    monkeypatch.setattr(m,'frames',frames)
    reader=lambda img: ('今天价格100元' if img[1,1]==180 else '你好世界',.99)
    old=m.extract_video_ocr(source,profile='dynamic',reader=reader)
    new=m.extract_video_ocr(source,profile='smart_hybrid',reader=reader)
    assert (old['samples'],new['samples'])==(36,24)
    assert (old['calls'],new['calls'])==(36,24)
    assert [(r['text'],r['start_ms'],r['end_ms']) for r in old['rows']]==[(r['text'],r['start_ms'],r['end_ms']) for r in new['rows']]


def test_sherpa_budget_prevents_model_access(tmp_path):
    from vnvoice.emotional_dubbing import analyse
    from vnvoice.video_tools import Cue
    d=InferenceDirector(60)
    for _ in range(6):
        with d.attempt('ctc',.1): pass
    class Forbidden:
        def create_stream(self): pytest.fail('model loaded despite budget')
    with pytest.raises(BudgetExhausted):
        analyse(make_pcm(tmp_path),[Cue(1000,2000,'你好世界')],Forbidden(),inference=d)
    assert d.report['denied']==1 and d.report['calls']==6


def test_hybrid_passes_same_director_to_recovery(tmp_path,monkeypatch):
    from vnvoice import video_ocr,subtitle_ai,subtitle_recovery
    from vnvoice.video_tools import Cue
    source=tmp_path/'a.mp4';source.write_bytes(b'x'); d=InferenceDirector(60)
    monkeypatch.setattr(video_ocr,'extract_video_ocr',lambda *a,**k:{'rows':[visual()],'dynamic_scan':{'grid_fps':8}})
    def transcribe(*a,**k):
        k['inference_session']['director']=d
        assert k['visual_evidence']==[visual()]
        with d.attempt('whisper_recovery',1): pass
        return [Cue(1000,2000,'今天价格100元')]
    def verify(source,report,**kw):
        assert kw['inference'] is d
        with d.attempt('hybrid_sensevoice',1): pass
        return report
    monkeypatch.setattr(subtitle_ai,'transcribe_video',transcribe)
    monkeypatch.setattr(subtitle_recovery,'verify',verify)
    result=video_ocr.recognize_visual(source,profile='smart_hybrid',hybrid=True,asr_options={'recognition_mode':'adaptive'},fusion_preference='reconstruct',fusion_report=tmp_path/'report.json',recover_missing=True)
    assert result['fusion_review']['optional_inference']['calls']==2


def test_hybrid_verify_denial_keeps_report_and_no_model_load(tmp_path,monkeypatch):
    from vnvoice import subtitle_recovery, chinese_asr, decoded_audio_cache
    from vnvoice.asr_evidence_cache import evidence
    d=InferenceDirector(60)
    for _ in range(6):
        with d.attempt('ctc',.1): pass
    p=make_pcm(tmp_path)
    monkeypatch.setattr(chinese_asr,'resolve_gap_verifier',lambda name,lang:(name,{'path':str(tmp_path)},None))
    def forbidden(*args): pytest.fail('model loaded after denial')
    monkeypatch.setattr(chinese_asr,'create_recognizer',forbidden)
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda source,target,**kw: target.write_bytes(p.read_bytes()) and {})
    report={'visual_original':[visual(text='今天价格很贵')],'result':[],'manual_candidates':[]}
    result=subtitle_recovery.verify(p,report,inference=d)
    assert result['recovery_budget']['inference_deferred_visual_indices']==[0]
    assert result['recovery_candidates']==[] and result['visual_original']==report['visual_original']
