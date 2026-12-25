from types import SimpleNamespace as S
from vnvoice.completeness_asr import internal_speech_gap
from vnvoice.pipeline_recovery import recover_selectively
from test_rc149_pipeline_recovery import make_pcm
from test_rc121_coverage import row, Model


def old_row():
    r=row(1,2,'你走'); r.words=[S(start=1.,end=1.2,word='你',probability=.99),S(start=1.8,end=2.,word='走',probability=.99)]
    return r


def test_gap_requires_speech_and_complete_timing():
    r=old_row()
    assert internal_speech_gap(r,[(16000,32000)])
    assert not internal_speech_gap(r,[(16000,19200),(28800,32000)])
    r.words[1].word='他'
    assert not internal_speech_gap(r,[(16000,32000)])


def test_opt_in_agreement_preserves_original(tmp_path):
    p=make_pcm(tmp_path); old=old_row(); m=Model(['你快走','你快走'])
    out,r=recover_selectively(m,p,[old],'zh',10,{'beam_size':3},[(16000,32000)],high_recall=True)
    assert out==[old] and m.calls==2 and r['completeness_checked']==1
    assert r['possible_omissions'][0]['missing']==['快']


def test_disagreement_and_substitution_not_proposed(tmp_path):
    p=make_pcm(tmp_path); old=old_row()
    for texts in (['你快走','你慢走'],['他快走']):
        out,r=recover_selectively(Model(texts),p,[old],'zh',10,{'beam_size':3},[(16000,32000)],high_recall=True)
        assert out==[old] and not r['possible_omissions'] and r['completeness_unverified']==1


def test_default_no_extra_calls(tmp_path):
    p=make_pcm(tmp_path); old=old_row(); m=Model([])
    out,r=recover_selectively(m,p,[old],'zh',10,{'beam_size':3},[(16000,32000)])
    assert out==[old] and m.calls==0


def test_budget_denied_keeps_candidate_unresolved(tmp_path):
    from vnvoice.inference_director import InferenceDirector
    p=make_pcm(tmp_path); old=old_row(); m=Model(['你快走'])
    d=InferenceDirector(10); d.report['call_limit']=1
    out,r=recover_selectively(m,p,[old],'zh',10,{'beam_size':3},[(16000,32000)],high_recall=True,inference=d)
    assert out==[old] and m.calls==1 and not r['possible_omissions']
    assert r['completeness_deferred']==1 and r['completeness_unverified']==1


def test_numeric_diagnostics():
    from vnvoice.recognition_report import recognition_diagnostics
    d=recognition_diagnostics({'recall_audit':{'completeness_planned':3,'completeness_checked':2,'completeness_deferred':1}})
    assert d['recall_audit']['completeness_planned']==3
    assert d['recall_audit']['completeness_deferred']==1
