import json
from copy import deepcopy
import pytest
from vnvoice.recognition_acceptance import compare_runs
from vnvoice.acceptance_suite import compare_suites
from test_rc153_acceptance_suite import fake_report
from test_rc156_adaptive_batch import row, run, choose_batch


def reports():
    a=fake_report(10);a['config']={'method':'ocr','ocr_profile':'smart_hybrid','ocr_engine':'tesseract'}
    a['telemetry']['sampled_peak_tree_rss_mib']=1000
    b=deepcopy(a);b['config']['ocr_profile']='foreground';b['telemetry']['elapsed_seconds']=8
    b['evidence']={'dynamic_scan':{'foreground_reused':12}}
    return a,b


def test_foreground_compare():
    a,b=reports()
    assert compare_runs(a,b,compare_foreground=True)['quality_gate']=='passed'
    b['evidence']['dynamic_scan']['foreground_reused']=0
    assert compare_runs(a,b,compare_foreground=True)['quality_gate']=='inconclusive'
    b['config']['ocr_engine']='rapid'
    with pytest.raises(ValueError): compare_runs(a,b,compare_foreground=True)
    with pytest.raises(ValueError): compare_runs(a,b,compare_batch=True,compare_foreground=True)


def suite(root, report, clips=3, repeats=3):
    root.mkdir();jobs=[]
    for i in range(clips):
        for j in range(repeats):
            name=f'{i}-{j}.json';sample=deepcopy(report);sample['identity']['source_sha256']=str(i);(root/name).write_text(json.dumps(sample));jobs.append(dict(id=str(i),repeat=j+1,report=name,status='completed'))
    p=root/'suite.json';p.write_text(json.dumps(dict(status='completed',jobs=jobs)));return p


@pytest.mark.parametrize('case,expected',[('good','passed_for_review'),('slow','failed'),('small','inconclusive'),('ram','failed'),('missing_ram','inconclusive'),('no_reuse','inconclusive')])
def test_experiment_gate(tmp_path,case,expected):
    a,b=reports()
    if case=='slow': b['telemetry']['elapsed_seconds']=10
    if case=='ram': b['telemetry']['sampled_peak_tree_rss_mib']=1300
    if case=='missing_ram': del b['telemetry']['sampled_peak_tree_rss_mib']
    if case=='no_reuse': b['evidence']['dynamic_scan']['foreground_reused']=0
    n=1 if case=='small' else 3
    r=compare_suites(suite(tmp_path/'a',a,n),suite(tmp_path/'b',b,n),compare_foreground=True)
    assert r['experiment_gate']['status']==expected
    assert r['experiment_gate']['auto_enable'] is False


def test_batch_word_outside_segment():
    r=row();r.words[0].start=3;r.words[0].end=4
    result,t,_=run([r]);assert result is None and t['batch_primary']['reason']=='missing_word_timing'
    assert choose_batch('small',120,4,{})==0
