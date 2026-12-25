import wave
from types import SimpleNamespace as S
from test_rc121_coverage import row
from vnvoice.coverage_asr import audit_coverage

class Engine:
    def __init__(self, batches): self.batches=iter(batches); self.calls=0
    def transcribe(self,*a,**kw):
        self.calls+=1
        return iter(next(self.batches)),None

def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x01\x00'*48000)
    return p

def audit(p,m,rows,**kw):
    return audit_coverage(m,p,p,rows,'zh',3,{'beam_size':3},**kw)

def test_reuse_confirmed_content(tmp_path):
    old=row(0,3,'你好',score=-1.2)
    m=Engine([[row(0,3,'你好')],[row(0,3,'你好')]])
    out,r=audit(pcm(tmp_path),m,[old],selective=True,contextual=True)
    assert out==[old] and m.calls==2 and r['contextual_content_reused']==1
    assert not r['timing_review_candidates']

def test_route_timing_review(tmp_path):
    old=row(0,3,'你好',score=-1.2)
    m=Engine([[row(.8,2.4,'你好')],[row(.8,2.4,'你好')]])
    out,r=audit(pcm(tmp_path),m,[old],selective=True,contextual=True)
    assert out==[old] and m.calls==2 and r['contextual_content_reused']==1
    assert r['timing_review_candidates'][0]['reason']=='context_agrees_text_not_timing'

def test_conflicting_context_fallback(tmp_path):
    old=row(0,3,'你好',score=-1.2)
    m=Engine([[row(0,3,'你好')],[row(.8,3,'你好')],[row(0,3,'你好')]])
    _,r=audit(pcm(tmp_path),m,[old],selective=True,contextual=True)
    assert m.calls==3 and r['contextual_timing_conflicts']==1 and not r['contextual_content_reused']

def test_gap_internal_timing_conflict(tmp_path):
    m=Engine([[row(0,1,'你'),row(1,3,'好')],[row(0,2,'你'),row(2,3,'好')]])
    out,r=audit(pcm(tmp_path),m,[])
    assert not out and r['gap_timing_conflicts']>0 and len(r['unresolved'])==1

def test_deep_keeps_isolated_review(tmp_path):
    old=row(0,3,'你好',score=-1.2)
    m=Engine([[row(0,3,'你好')]]*3)
    _,r=audit(pcm(tmp_path),m,[old],contextual=True)
    assert m.calls==3 and not r['contextual_content_reused']


def test_lean_single_retry_routes_timing(tmp_path):
    from test_rc149_pipeline_recovery import make_pcm, run
    old=row(1,2,'你好',score=-1.4)
    m=Engine([[row(.5,.9,'你好')]])
    out,r=run(m,make_pcm(tmp_path),[old],[(16000,32000)])
    assert out==[old] and m.calls==1
    assert r['timing_review_candidates'][0]['reason']=='retry_agrees_text_not_timing'


def test_lean_small_change_retained(tmp_path):
    from test_rc149_pipeline_recovery import make_pcm, run
    old=row(1,2,'你好',score=-1.4)
    m=Engine([[row(.1,.9,'你好')]])
    out,r=run(m,make_pcm(tmp_path),[old],[(16000,32000)])
    assert out[0].start==1.1 and not r['timing_review_candidates']


def test_precise_alignment_admission_exact_identity():
    from vnvoice.video_tools import Cue
    from vnvoice.recovery_decision import matching_cues, timing_review
    from vnvoice.timecode_intelligence import select_ctc_regions
    records=[timing_review(row(1,2,'你好'),'retry')]
    cues=[Cue(1000,2000,'你好'),Cue(3000,4000,'你好')]
    selected,missed=matching_cues(cues,records)
    assert selected=={0} and missed==0
    assert select_ctc_regions(cues,cues,timing_review=selected)==({0},0)
    assert matching_cues([Cue(1000,2000,'其他')],records)==(set(),1)
    assert matching_cues([cues[0],cues[0]],records)==(set(),1)


def test_report_timing_candidates_without_transcript():
    from vnvoice.recognition_report import recognition_diagnostics,diagnostic_issues
    d=recognition_diagnostics({'recall_audit':{'timing_review_candidates':[{'original':'private'}],'contextual_content_reused':2}})
    assert d['recall_audit']['timing_review_candidates_count']==1
    assert 'private' not in str(d) and 'timecode' in diagnostic_issues(d)[0][2]


def test_lean_omission_internal_conflict(tmp_path):
    from test_rc149_pipeline_recovery import make_pcm, run
    from test_rc357_internal_omissions import old_row
    def words(split):
        r=row(0,1,'你快走')
        r.words=[S(start=0,end=split,word='你',probability=.9), S(start=split,end=.95,word='快走',probability=.9)]
        return r
    old=old_row(); m=Engine([[words(.1)],[words(.6)]])
    out,r=run(m,make_pcm(tmp_path),[old],[(16000,32000)],high_recall=True)
    assert out==[old] and m.calls==2 and not r['possible_omissions']
    assert r['omission_timing_conflicts']==1 and r['completeness_unverified']==1
