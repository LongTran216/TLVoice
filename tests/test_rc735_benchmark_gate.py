import copy
from vnvoice.benchmark_gate import production_gate
from vnvoice.subtitle_benchmark import compare
from vnvoice.recognition_benchmark_metrics import evaluate
from vnvoice.video_tools import Cue


def fixture():
    a={}; b={}; clips=[]; comparisons=[]
    for n in range(3):
        clips.append(dict(repeats=3,speedup=1.25))
        for repeat in range(1,4):
            ref=[Cue(100,900,'hello world')]; m=compare(ref,ref);m['recognition_diagnostics']=evaluate(ref,ref,'en')
            r=dict(identity=dict(source_sha256=f'{n:064x}',reference_sha256='a'*64,duration_ms=1000),metrics=m,telemetry=dict(rtf=5,elapsed_seconds=5,sampled_peak_tree_rss_mib=100),config=dict(method='asr',options=dict(language='en')),environment=dict(platform='test',python='3.11',packages={'numpy':'2'}),primary_weights={'model.bin':'b'*64})
            a[(str(n),repeat)]=r;b[(str(n),repeat)]=copy.deepcopy(r)
            b[(str(n),repeat)]['telemetry'].update(rtf=4,elapsed_seconds=4)
            comparisons.append(dict(quality_gate='passed',ram_peak_delta_mib=0))
    return a,b,comparisons,clips


def test_valid():
    r=production_gate(*fixture()); assert r['status']=='passed_for_review' and not r['auto_release']


def test_bad_cer():
    a,b,c,d=fixture(); b['0',1]['metrics']['cer']=.4
    assert production_gate(a,b,c,d)['status']=='inconclusive'


def test_bad_coverage():
    a,b,c,d=fixture(); b['0',1]['metrics']['coverage']['missed_ms']=123
    assert production_gate(a,b,c,d)['status']=='inconclusive'


def test_missing_ram():
    a,b,c,d=fixture(); b['0',1]['telemetry'].pop('sampled_peak_tree_rss_mib'); c[0]['ram_peak_delta_mib']=None
    assert production_gate(a,b,c,d)['status']=='inconclusive'


def test_duplicates():
    a,b,c,d=fixture()
    for r in b.values(): r['identity']['source_sha256']='a'*64
    assert production_gate(a,b,c,d)['status']=='inconclusive'


def test_regression():
    a,b,c,d=fixture(); d[0]['speedup']=1.01
    assert production_gate(a,b,c,d)['status']=='failed'


def test_rtf():
    a,b,c,d=fixture(); b['0',1]['telemetry']['rtf']=.1
    assert production_gate(a,b,c,d)['status']=='inconclusive'


def test_suite_integration(tmp_path):
    import json
    from vnvoice.acceptance_suite import compare_suites
    a,b,_,_=fixture()
    paths=[]
    for name,rows in [('a',a),('b',b)]:
        root=tmp_path/name;root.mkdir();jobs=[]
        for (clip,repeat),r in rows.items():
            r.update(status='completed',version=name,cache_policy='cold')
            file=f'{clip}-{repeat}.json';(root/file).write_text(json.dumps(r))
            jobs.append(dict(id=clip,repeat=repeat,report=file,status='completed'))
        p=root/'suite.json';p.write_text(json.dumps(dict(status='completed',jobs=jobs)));paths.append(p)
    assert compare_suites(*paths,production=True)['production_gate']['status']=='passed_for_review'
    assert compare_suites(*paths)['production_gate'] is None
