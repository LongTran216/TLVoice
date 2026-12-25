"""Direct comparison of fixture PCM + controlled empty decoder, not WER/RTF."""
import argparse,json,os,subprocess,sys,wave
from pathlib import Path
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]
REGIONS=[(500,960),(4000,5000),(8500,9548)]
def probe(root):
    from vnvoice import __version__
    from vnvoice.gap_batch_asr import recognize_packed
    from vnvoice.deep_gap_recovery import recover_residual
    from vnvoice.recovery_policy import DecodeBudget
    from vnvoice.recovery_stop import balanced_attempt_complete
    from vnvoice.subtitle_completion import CompletionRun
    from vnvoice.auto_recovery_ledger import record_empty,restore_history
    from vnvoice.recognition_quality_controller import final_quality
    import tempfile
    class Model:
        def __init__(self):self.calls=[]
        def transcribe(self,x,**kw):self.calls.append(len(x));return iter([]),S(language='en')
    opts={'beam_size':3,'patience':1}
    m=Model()
    with wave.open(str(root/'tests/media/rc52/narration.wav')) as f:
        p=recognize_packed(m,f,REGIONS,'en',opts,retry=False,budget=DecodeBudget(2,10))
        d=recover_residual(m,f,REGIONS,p,'en',opts,mode='balanced',budget=DecodeBudget(1,3))
    d.recovery_attempt_complete=balanced_attempt_complete('balanced',REGIONS,REGIONS,p.packed_report,d.deep_report)
    if p.packed_report.get('attempt_schema')==1:
        from vnvoice.recovery_attempt_evidence import balanced_windows
        d.recovery_attempt_windows=balanced_windows('balanced',REGIONS,REGIONS,p.packed_report,d.deep_report,d)
    with tempfile.TemporaryDirectory() as t:
        record_empty(Path(t),'a'*64,12000,REGIONS,d)
        history=restore_history(Path(t),'a'*64,12000)
        pending=CompletionRun().plan(REGIONS,[],12000,prior_empty=history)[0]
        # Same fresh task and decoder caps, isolate the effect of exact resume.
        m2=Model()
        with wave.open(str(root/'tests/media/rc52/narration.wav')) as f:
            p2=recognize_packed(m2,f,pending,'en',opts,retry=False,budget=DecodeBudget(2,10))
            d2=recover_residual(m2,f,pending,p2,'en',opts,mode='balanced',budget=DecodeBudget(1,3))
    c=dict(speech_spans=[(0,64000)],recall_audit={'unresolved':[dict(start=.5,end=1.,reason='vad_pcm_zero_conflict')]})
    q=final_quality([],c)
    return dict(version=__version__,history=history,pending=pending,pending_ms=sum(b-a for a,b in pending),
                first_samples=m.calls,next_samples=m2.calls,first_proposals=len(d),next_proposals=len(d2),
                first_deferred=d.deep_report['deferred'],next_deferred=d2.deep_report['deferred'],
                typed=q['review_targets'].get('typed_regions',[]))
def compare(baseline,candidate,candidate_version='18.0.266rc1084'):
    def child(root):
        e=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=e,timeout=60))
    b,c=child(baseline),child(candidate)
    gates=dict(version=b['version']=='18.0.265rc1083' and c['version']==candidate_version,
        first_inference_parity=b['first_samples']==c['first_samples'],
        partial_history_exact=b['history']==[] and c['history']==[[4000,5000],[8500,9548]],
        pending_exact=c['pending']==[[500,960]],
        target_work_reduction=b['pending_ms']==2508 and c['pending_ms']==460,
        resumed_decoder_audio_reduced=sum(c['next_samples'])<sum(b['next_samples']),
        deferred_work_reached=b['next_deferred']==1 and c['next_deferred']==0,
        no_fabrication=b['first_proposals']==c['first_proposals']==b['next_proposals']==c['next_proposals']==0,
        source_conflict_label=any('residual_pcm_conflict' in r['reasons'] for r in c['typed']) and not b['typed'])
    return dict(scope='Real repository speech PCM, scripted empty ASR, fixed budgets, no production-model accuracy or runtime assertion.',baseline=b,candidate=c,gates=gates,passed=all(gates.values()))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
