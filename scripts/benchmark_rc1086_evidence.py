"""Paired baseline/candidate controlled decoder using the checked-in WAV/SRT.

This is a decision benchmark, not a measurement of Whisper accuracy.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as S
from unittest.mock import patch
from dataclasses import replace

ROOT=Path(__file__).resolve().parents[1]
def worker(root, legacy):
    sys.path.insert(0,str(root/'src'))
    from vnvoice import __version__, region_asr, model_manager, decoded_audio_cache
    from vnvoice.video_tools import parse_srt
    from vnvoice.subtitle_benchmark import compare
    from vnvoice.recognition_benchmark_metrics import evaluate
    source=ROOT/'tests/media/rc52/narration.wav'
    ref=parse_srt((source.parent/'reference.srt').read_text(encoding='utf-8-sig'))
    original=[replace(ref[0]),replace(ref[1],text='We need to stay now.'),replace(ref[2])]
    responses=[ref[0].text,ref[1].text,'I will not see you tomorrow.'] if legacy else [ref[0].text,ref[1].text,ref[1].text,'I will not see you tomorrow.',ref[2].text]
    calls=[]
    with TemporaryDirectory() as tmp:
        model=Path(tmp)/'model';model.mkdir();(model/'config.json').write_text('{}')
        class Model:
            def transcribe(self,audio,**kw):
                text=responses[len(calls)];calls.append(dict(samples=len(audio),beam=kw['beam_size']))
                return iter([S(start=.01,end=len(audio)/16000-.01,text=text,words=[],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)]),S(language=kw['language'])
        with patch.object(model_manager,'inspect_model',return_value=dict(ready=True,path=str(model))),patch.object(decoded_audio_cache,'prepare_audio',side_effect=lambda src,dst,**kw:shutil.copyfile(src,dst)),patch.object(region_asr._LazyRegionModel,'transcribe',side_effect=Model().transcribe):
            regions=[(i,c.start_ms,c.end_ms) for i,c in enumerate(original)]
            opts={} if legacy else dict(original_texts={i:c.text for i,c in enumerate(original)})
            result=region_asr.recognize_cue_regions.__wrapped__(source,regions,'en','small',5,skip_exact_silence=True,**opts)
    # Synthetic acceptance of every offered proposal tests safety of admission.
    proposed=[(i,t) for i,t in result if t and t!=original[i].text]
    pred=list(original)
    for i,t in proposed:pred[i]=replace(pred[i],text=t)
    return dict(version=__version__,calls=len(calls),decoded_samples=sum(c['samples'] for c in calls),
                hypotheses=result,proposed=proposed,conflicting_or_empty=sum(not t for _,t in result),
                metrics=compare(ref,pred),diagnostics=evaluate(ref,pred,'en'),
                incorrect_proposals=sum(t!=ref[i].text for i,t in proposed),
                input_metrics=compare(ref,original))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker',type=Path);p.add_argument('--legacy',action='store_true')
    p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.worker:
        print(json.dumps(worker(a.worker,a.legacy),ensure_ascii=False));return 0
    if not a.baseline or not a.output:p.error('--baseline and --output required')
    def run(root,legacy):
        args=[sys.executable,str(Path(__file__).resolve()),'--worker',str(root)]
        if legacy:args.append('--legacy')
        return json.loads(subprocess.check_output(args,text=True,encoding='utf-8',env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')))
    old,new=run(a.baseline.resolve(),True),run(ROOT,False)
    gates=dict(version=old['version']=='18.0.267rc1085' and new['version']=='18.0.268rc1086',
               no_wrong_proposal=new['incorrect_proposals']==0 and old['incorrect_proposals']==1,
               agreed_correction=new['proposed']==[[1,'We need to move now.']],
               fewer_scripted_edits=new['metrics']['edits']<old['metrics']['edits'],
               bounded_calls=new['calls']==5 and old['calls']==3,
               unchanged_timecodes=new['metrics']['coverage']==old['metrics']['coverage'])
    report=dict(scope='True bundled WAV and supplied reference SRT; scripted decoder; synthetic accept-all, not human or real ASR benchmark.',baseline=old,candidate=new,gates=gates,passed=all(gates.values()))
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'baseline':{'cer':old['metrics']['cer'],'wer':old['diagnostics']['wer'],'calls':old['calls'],'samples':old['decoded_samples']},'candidate':{'cer':new['metrics']['cer'],'wer':new['diagnostics']['wer'],'calls':new['calls'],'samples':new['decoded_samples']}},ensure_ascii=False,indent=2))
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
