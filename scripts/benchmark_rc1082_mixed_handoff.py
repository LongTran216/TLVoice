"""Compare actual mixed controller dispatch and handoff against previous RC1082.

Synthetic interval targets and mock worker only: no claim of ASR speed or accuracy.
"""
import argparse,ast,inspect,json,os,subprocess,sys,tempfile
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch

SPANS=[(0,1000),(2000,3000),(4000,5000)]
DURATION=6000
class Empty(list):recovery_attempt_complete=True

def probe(root):
    from vnvoice.auto_recovery_ledger import record_empty,restore_history
    from vnvoice.completion_pipeline import pipeline_key
    from vnvoice.mixed_review import MixedReview
    from vnvoice.subtitle_completion import CompletionRun
    from vnvoice.subtitle_evidence_store import EPOCH
    k=('source','identity','state',(('source','identity',('small','vi',5,True),'','dialogue','modelhash',123,EPOCH),'none'),'normal',DURATION,())
    strict=pipeline_key(k[3],[],SPANS,DURATION,k[4],k[6])
    t=ast.parse((root/'src/vnvoice/main.py').read_text(encoding='utf-8'))
    node=next(n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name=='_video_collect_mixed_next')
    def run(folder,prior,finish):
        if prior:assert record_empty(folder,strict,DURATION,prior,Empty())
        pending=MixedReview(k);pending.automatic=True
        box=Mock()
        ui=S(_mixed_subtitle_review=pending,_video_recovery_context=lambda:('source','identity','state',[]),
             _video_mixed_key=lambda *a:k,_video_project_duration=lambda:DURATION,
             video_asr_resume=S(isChecked=lambda:True),video_status=Mock(),_video_run_missing_regions=Mock())
        g={'__package__':'vnvoice','__name__':'vnvoice.main','PROJECT_DIR':folder,'QMessageBox':box}
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<controller>','exec'),g)
        step=g[node.name]
        with patch('vnvoice.speech_workspace.validated_speech_spans',return_value=SPANS):
            step(ui,pending);box.warning.assert_not_called()
            targets=ui._video_run_missing_regions.call_args.args[0]
            total=sum(b-a for a,b in targets)
            overlap=sum(max(0,min(b,y)-max(a,x)) for a,b in targets for x,y in prior)
            if not finish:return dict(target_ms=total,repeated_ms=overlap)
            # All balanced and retry batches complete with no proposals;
            # confirm balanced only, even when retry worker itself finishes.
            kwargs={'complete':True} if 'complete' in inspect.signature(pending.finish_recovery_batch).parameters else {}
            while pending.recovery_cursor<len(pending.recovery_batches):
                i=pending.recovery_cursor
                pending.finish_recovery_batch(k,i,[],[],partial=True,**kwargs)
            pending.prepare_retry()
            while pending.recovery_cursor<len(pending.recovery_batches):
                i=pending.recovery_cursor
                pending.finish_recovery_batch(k,i,[],[],partial=True,**kwargs)
            pending.stage(k,'timing',[],[]);pending.stage(k,'content',[],[])
            step(ui,pending);box.warning.assert_not_called()
            auto,_=CompletionRun().plan(SPANS,[],DURATION,prior_empty=restore_history(folder,strict,DURATION))
            return {'next_auto_target_ms':sum(b-a for a,b in auto)}
    with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
        return dict(**run(Path(a),SPANS[:1],False),**run(Path(b),[],True))

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,text=True))
    b,c=child(baseline),child(candidate)
    gates={'only_new_targets':b['target_ms']>c['target_ms']==2000,
           'no_repeated_target':b['repeated_ms']==1000 and c['repeated_ms']==0,
           'back_to_auto':b['next_auto_target_ms']==3000 and c['next_auto_target_ms']==0}
    return dict(scope='Synthetic controller dispatch and persisted interval evidence; no model or latency measurement',baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve())))
    else:
        d=compare(a.baseline.resolve(),Path(__file__).resolve().parents[1])
        if a.output:a.output.write_text(json.dumps(d,indent=2),encoding='utf-8')
        print(json.dumps(d,indent=2));sys.exit(0 if d['passed'] else 1)
