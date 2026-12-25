import copy
import json
import pytest
from vnvoice.acceptance_suite import plan, compare_suites, run_suite
from vnvoice.stage_profiler import summarize


def test_stage_nested_not_double_counted():
    r=summarize(20,{'stage_seconds':{'primary':5,'recovery':2},'whisper_inference_seconds':4},{'coarse_seconds':8,'refinement_seconds':2,'hybrid_seconds':9})
    assert r['largest_measured_stage']=='hybrid_seconds' and r['unattributed_seconds']==1
    assert r['nested_whisper'][0]['seconds']==4
    assert summarize(20)['unattributed_seconds'] is None


def test_plan(tmp_path):
    for file in ('a.mp4','a.srt'): (tmp_path/file).touch()
    m=dict(repeats=2,defaults={'model':'medium'},clips=[dict(id='clip1',source='a.mp4',reference='a.srt',options={'method':'ocr','roi':[0,0.7,1,0.3],'ocr_engine':'rapid'})])
    jobs=plan(m,tmp_path)
    assert len(jobs)==2 and jobs[1]['repeat']==2 and '--ocr-engine' in jobs[0]['flags']
    for id in ('../oops','a/b'):
        bad=copy.deepcopy(m);bad['clips'][0]['id']=id
        with pytest.raises(ValueError): plan(bad,tmp_path)
    bad=copy.deepcopy(m);bad['clips'].append(copy.deepcopy(bad['clips'][0]))
    with pytest.raises(ValueError): plan(bad,tmp_path)
    bad=copy.deepcopy(m);bad['clips'][0]['options']['roi']=[0,0,2,1]
    with pytest.raises(ValueError): plan(bad,tmp_path)


def fake_report(seconds, cer=0):
    return dict(status='completed',version='test',identity={'id':1},config={},environment={},cache_policy='cold',primary_weights=None,metrics=dict(cer=cer,coverage=dict(missed_ms=0,extra_ms=0),boundaries=dict(matched=1,onset={'p95_absolute_ms':10},offset={'p95_absolute_ms':10})),telemetry=dict(elapsed_seconds=seconds,rtf=seconds/10))


def make_suite(root, times, bad=False):
    root.mkdir(); jobs=[]
    for i,t in enumerate(times,1):
        filename=f'{i}.json';(root/filename).write_text(json.dumps(fake_report(t,.1 if bad and i==1 else 0)))
        jobs.append(dict(id='clip',repeat=i,report=filename,status='completed'))
    path=root/'suite.json';path.write_text(json.dumps(dict(status='completed',jobs=jobs)));return path


def test_compare(tmp_path):
    a=make_suite(tmp_path/'a',[10,12,14]); b=make_suite(tmp_path/'b',[5,6,7]); c=make_suite(tmp_path/'c',[5,6,7],True)
    r=compare_suites(a,b)
    assert r['quality_gate']=='passed' and r['clips'][0]['speedup']==2
    assert compare_suites(a,c)['quality_gate']=='failed'
    r=json.loads((b.parent/'1.json').read_text());r['identity']={'id':2};(b.parent/'1.json').write_text(json.dumps(r))
    with pytest.raises(ValueError,match='identity'): compare_suites(a,b)


def test_suite_runs_fresh_process_and_failure(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from vnvoice import acceptance_suite
    for file in ('a.mp4','a.srt'): (tmp_path/file).touch()
    m=tmp_path/'manifest.json';m.write_text(json.dumps(dict(repeats=2,clips=[dict(id='clip',source='a.mp4',reference='a.srt')])))
    calls=[]
    def run(cmd,**kw):
        calls.append(cmd);assert kw['env']['HF_HUB_OFFLINE']=='1'
        if len(calls)==1:
            out=__import__('pathlib').Path(cmd[5]);out.mkdir();(out/'report.json').write_text(json.dumps(fake_report(1)))
            return SimpleNamespace(returncode=0)
        return SimpleNamespace(returncode=1)
    monkeypatch.setattr(acceptance_suite.subprocess,'run',run)
    r=run_suite(m,tmp_path/'results')
    assert r['status']=='failed' and [j['status'] for j in r['jobs']]==['completed','failed']
    assert len(calls)==2
    with pytest.raises(FileExistsError): run_suite(m,tmp_path/'results')


def test_workspace_policy_fast(tmp_path, monkeypatch):
    import wave
    from vnvoice import model_manager, subtitle_ai
    from vnvoice.recognition_acceptance import evaluate_run
    from vnvoice.video_tools import Cue, write_srt
    source=tmp_path/'clip.wav'; ref=tmp_path/'ref.srt'; model=tmp_path/'model';model.mkdir()
    (model/'model.bin').write_bytes(b'test')
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,16000,'NONE','not compressed'));f.writeframes(b'\0'*32000)
    write_srt([Cue(100,800,'hello')],ref)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a,**kw:dict(ready=True,path=str(model)))
    def fake(source,**kw):
        assert kw['alignment_mode']=='fast' and not kw['gap_recovery'] and kw['audio_enhancement']=='off'
        return [Cue(100,800,'hello')]
    monkeypatch.setattr(subtitle_ai,'transcribe_video',fake)
    r=evaluate_run(source,ref,tmp_path/'out',dict(model_size='small',recognition_mode='fast',alignment_mode='precise',audio_enhancement='recall_auto'),workspace_policy=True)
    assert r['config']['workspace_policy'] and r['config']['options']['alignment_mode']=='fast'
