from types import SimpleNamespace as S
import pytest
from vnvoice.precision_content import classify, temporal_content
from vnvoice.video_tools import Cue
from vnvoice.cue_risk import review_rows

@pytest.mark.parametrize('a,b', [('1.5','15'),('-5','5'),('now here','nowhere'),('không ăn','khôngăn'),('1,000','1000'),("can't",'cant'),('你好？不是','你好不是')])
def test_meaning_not_false_match(a,b):
    assert classify(a,b)=='change'

def test_presentation_and_additions():
    assert classify('xin chào','Xin chào!')=='match'
    assert classify('你好','你们好')=='addition'
    assert classify('tôi đi','tôi đang đi')=='addition'
    assert classify('a','...')=='unknown'
    assert classify('café','cafe\u0301')=='match'

def test_global_cer_and_coverage_can_hide_temporal_errors():
    from vnvoice.subtitle_benchmark import compare
    # Same row text order, same total time coverage; subtitles are attached
    # to the wrong disjoint time windows (possible with unordered rows).
    ref=[Cue(0,1000,'甲'),Cue(2000,3000,'乙')]
    bad=[Cue(2000,3000,'甲'),Cue(0,1000,'乙')]
    global_metrics=compare(ref,bad)
    assert global_metrics['cer']==0 and global_metrics['coverage']['missed_ms']==0
    assert temporal_content(ref,bad)['cer']==1
    assert temporal_content(ref,ref)['cer']==0

def test_temporal_content_split_merge_and_extra():
    ref=[Cue(0,2000,'你好世界')]
    pred=[Cue(0,1000,'你好'),Cue(1000,2000,'世界')]
    assert temporal_content(ref,pred)['edits']==0
    pred.append(Cue(2500,3000,'啊'))
    assert temporal_content(ref,pred)['unmatched_prediction_components']==1
    assert temporal_content(ref,pred)['edits']==1

def test_row_specific_word_activity_review():
    cues=[Cue(0,2000,'abc')]
    words={0:[S(start_ms=100,end_ms=400),S(start_ms=600,end_ms=1000)]}
    rows=review_rows(cues,[(500,700)],words,[],{}, {0})
    assert any(r[1]=='Từ/VAD' and r[3] for r in rows)
    assert not any(r[1]=='Từ/VAD' for r in review_rows(cues,None,words,[],{},set()))

def test_metric_comparison_gate():
    from vnvoice.recognition_acceptance import compare_runs
    from copy import deepcopy
    # Use existing report fixture and add valid new evidence.
    from test_rc170_recognition_acceptance import reports
    a,_=reports()
    # Fixture signature may vary; build explicit diagnostic fields if missing.
    d=dict(uncovered_reference_cues=0,uncovered_prediction_cues=0,under_half_reference_cues=0,under_half_prediction_cues=0,wer=None)
    a['metrics']['recognition_diagnostics']=dict(d,temporal_content=dict(policy='overlap_component_cer_v1',reference_chars=10,edits=0,cer=0))
    b=deepcopy(a); b['metrics']['recognition_diagnostics']['temporal_content'].update(edits=2,cer=.2)
    assert compare_runs(a,b)['checks']['temporal_content_not_worse'] is False
    del b['metrics']['recognition_diagnostics']['temporal_content']
    assert compare_runs(a,b)['checks']['temporal_content_not_worse'] is None
