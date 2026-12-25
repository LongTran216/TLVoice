"""Reproduce automatic-entry dispatch reductions with synthetic timeline geometry.

No model calls or runtime-speed claims. Baseline is the original RC1082 source.
"""
import argparse,json,os,subprocess,sys,tempfile
from pathlib import Path

def probe():
    from vnvoice import auto_recovery_ledger as ledger
    from vnvoice.completion_checkpoint import save_reviewed_batch
    from vnvoice.subtitle_completion import CompletionRun
    from vnvoice.video_tools import Cue
    from types import SimpleNamespace as S
    class Empty(list): recovery_attempt_complete=True
    done=S(recovery_attempt_complete=True)
    key,other='a'*64,'b'*64
    spans=[(0,10000),(20000,30000),(40000,50000)]
    history=getattr(ledger,'restore_history',ledger.restore_empty)
    with tempfile.TemporaryDirectory() as root:
        run=CompletionRun(max_target_ms=10000)
        run.plan(spans,[],50000);run.record_result(done)
        assert save_reviewed_batch(root,key,run)
        assert ledger.record_empty(root,key,50000,[spans[1]],Empty())
        windows,_=CompletionRun().plan(spans,[],50000,prior_empty=history(root,key,50000))
        switch_ms=sum(b-a for a,b in windows)
    with tempfile.TemporaryDirectory() as root:
        assert ledger.record_empty(root,key,50000,[spans[0]],Empty())
        run=CompletionRun(max_target_ms=10000)
        run.plan(spans,[],50000,prior_empty=history(root,key,50000));run.record_result(done)
        assert save_reviewed_batch(root,other,run)
        if hasattr(ledger,'record_confirmed'): assert ledger.record_confirmed(root,other,50000,run)
        windows,_=CompletionRun().plan(spans,[Cue(*spans[1],'approved')],50000,prior_empty=history(root,other,50000))
        edit_ms=sum(b-a for a,b in windows)
    return {'switch_target_ms':switch_ms,'post_approval_target_ms':edit_ms}

def compare(baseline,candidate):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe'],cwd=root,env=env,text=True))
    b,c=child(baseline),child(candidate)
    gates={k:c[k]==10000 and b[k]==20000 for k in b}
    return dict(scope='Synthetic scheduling geometry; no real ASR or latency measurement',baseline=b,candidate=c,gates=gates,passed=all(gates.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',action='store_true');p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.probe:print(json.dumps(probe()))
    else:
        data=compare(a.baseline.resolve(),Path(__file__).resolve().parents[1])
        if a.output:a.output.write_text(json.dumps(data,indent=2),encoding='utf-8')
        print(json.dumps(data,indent=2));sys.exit(0 if data['passed'] else 1)
