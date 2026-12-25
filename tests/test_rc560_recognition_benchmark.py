import copy
from vnvoice.video_tools import Cue
from vnvoice.recognition_benchmark_metrics import evaluate, suite_summary
from vnvoice.recognition_acceptance import compare_runs
from test_rc153_acceptance_suite import fake_report


def test_temporal_union_and_wer():
    r=[Cue(0,1000,'hello world'),Cue(1500,2000,'again'),Cue(2500,3000,'bye')]
    p=[Cue(0,400,'hello'),Cue(200,600,'world'),Cue(1500,1600,'again'),Cue(3100,3500,'noise')]
    d=evaluate(r,p,'en')
    assert d['uncovered_reference_cues']==1 and d['under_half_reference_cues']==2
    assert d['uncovered_prediction_cues']==1 and d['under_half_prediction_cues']==1
    assert d['wer']==.25 and d['reference_word_units']==4
    assert evaluate(r,p,'zh')['wer'] is None
    assert evaluate(r,p,'auto')['wer'] is None


def test_empty_predictions():
    d=evaluate([Cue(100,500,'xin chào')],[],'vi')
    assert d['wer']==1 and d['uncovered_reference_cues']==1
    assert d['uncovered_prediction_cues']==0


def test_gate_and_old_report():
    a=fake_report(10); b=copy.deepcopy(a)
    a['metrics']['recognition_diagnostics']=evaluate([Cue(0,500,'hi')],[Cue(0,500,'hi')],'en')
    b['metrics']['recognition_diagnostics']=evaluate([Cue(0,500,'hi')],[],'en')
    assert compare_runs(a,b)['quality_gate']=='failed'
    del b['metrics']['recognition_diagnostics']
    assert compare_runs(a,b)['quality_gate']=='inconclusive'


def test_suite_median_not_repeat_weighted():
    from vnvoice.subtitle_benchmark import compare
    def report(ref,pred,t,language='en'):
        r=fake_report(t);r['identity']['duration_ms']=4000
        r['metrics']=compare(ref,pred)
        r['metrics']['recognition_diagnostics']=evaluate(ref,pred,language)
        return r
    ref=[Cue(0,1000,'hello')]
    same=report(ref,ref,2)
    miss=report(ref,[],8)
    chinese=report([Cue(0,2000,'你好')],[],4,'zh')
    result=suite_summary({('a',1):same,('a',2):same,('a',3):miss,('b',1):chinese})
    assert result['cer']==2/7 and result['wer']==0 and result['wer_clips']==1
    assert result['missed_ms']==2000 and result['missed_time_rate']==2/3
    assert result['median_clip_time_sum']==6 and result['rtf']==.75
    assert result['max_sampled_rss_mib'] is None
