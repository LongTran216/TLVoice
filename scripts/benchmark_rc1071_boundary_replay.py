"""Controlled A/B on real user PCM. Whisper outputs, existing native words and VAD are SCRIPTED
to isolate boundary conflict admission and retry-policy behavior, not actual ASR accuracy."""
import argparse,hashlib,json,os,subprocess,sys,tempfile,wave,zipfile
from pathlib import Path
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]
def w(a,b,t,p=.96):return S(start=a,end=b,word=t,probability=p)
def row(a,b,words,t=None):return S(start=a,end=b,text=t if t is not None else ''.join(x.word for x in words),words=words,avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)

def worker(path,out,variant):
    from vnvoice.pipeline_recovery import recover_selectively
    from vnvoice.inference_director import InferenceDirector
    cases=[]
    definitions=[('clear_anchors',True),('wrong_left_context',False),('wrong_right_context',False),('wrong_second_view',False),
                 ('weak_existing_anchor',True),('no_complete_anchor',True),('ambiguous_segmentation',True),
                 ('timing_disagreement',False),('budget_exhaustion',False)]
    for i,(name,expected) in enumerate(definitions):
        with tempfile.TemporaryDirectory() as tmp:
            clip=Path(tmp)/'clip.wav'
            with wave.open(str(path),'rb') as f:
                assert f.getparams()[:3]==(1,2,16000)
                f.setpos((10+i*19)*16000);data=f.readframes(12*16000)
            assert len(data)==12*32000 and any(data)
            with wave.open(str(clip),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(data)
            old=[row(2,3,[w(2,2.49,'先'),w(2.49,2.96,'前',.55 if name=='weak_existing_anchor' else .96)]),
                 row(4,5,[w(4.05,4.55,'后'),w(4.55,5,'末')])]
            if name=='no_complete_anchor':old=[row(2,3,[w(2,3,'前')]),row(4,5,[w(4,5,'后')])]
            if name=='ambiguous_segmentation':old[0]=row(2,3,[w(2,2.49,'先'),w(2.49,2.73,'前'),w(2.73,2.96,'面')])
            def view(left='前',right='后',start=.65):
                return [row(.1,2.15,[w(.1,.55,left),w(start,1.55,'中'),w(1.65,2.15,right)])]
            raw=view();confirm=view()
            if name in ('wrong_left_context','weak_existing_anchor','ambiguous_segmentation'):raw=confirm=view(left='错')
            if name=='wrong_right_context':raw=confirm=view(right='错')
            if name=='wrong_second_view':confirm=view(left='错')
            if name=='timing_disagreement':confirm=view(start=.83)
            class Model:
                def __init__(self):self.calls=[];self.context_calls=0
                def transcribe(self,audio,**kwargs):
                    sec=len(audio)/16000;self.calls.append(sec)
                    if sec>1.1:
                        self.context_calls+=1
                        return (raw if self.context_calls==1 else confirm),S(language='zh')
                    return [],S(language='zh')
            model=Model();pending=[];budget=None
            if name=='budget_exhaustion':
                budget=InferenceDirector(12,high_recall=True);budget.report.update(call_limit=2,audio_limit=10.)
            final,report=recover_selectively(model,clip,old,'zh',12.,{'beam_size':3},[(2*16000,5*16000)],high_recall=True,adaptive_gaps=True,omission_preflight=True,pending=pending,inference=budget,contextual_native_retry=True,**({'context_boundary_guard':True} if variant=='candidate' else {}))
            assert old[0] in final and old[1] in final
            inserted=[r for r in final if r not in old]
            correct_insert=bool(len(inserted)==1 and inserted[0].text=='中' and 3<=inserted[0].start<inserted[0].end<=4 and all(3<=w.start<w.end<=4 for w in inserted[0].words))
            assert not inserted or correct_insert
            cases.append(dict(name=name,expected=expected,inserted=correct_insert,whisper_calls=len(model.calls),decoded_seconds=report['decoded_seconds'],
                              recovered=[dict(text=r.text,start=r.start,end=r.end) for r in inserted],
                              unresolved=report['unresolved'],pending=len(pending),boundary_conflicts=report.get('context_boundary_conflicts',0),
                              skipped_confirmations=report.get('context_boundary_skipped_confirmations',0),source_pcm_start_seconds=10+i*19,
                              source_pcm_sha256=hashlib.sha256(data).hexdigest()))
    Path(out).write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('wav');p.add_argument('baseline_zip');p.add_argument('--output',default=str(ROOT/'reports/rc1071_boundary_replay.json'));a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        with zipfile.ZipFile(a.baseline_zip) as z:
            for e in z.infolist():
                if e.filename.startswith('VNVoice/src/') and not e.is_dir():
                    if not (d/e.filename).resolve().is_relative_to(d.resolve()):raise ValueError('unsafe archive')
                    z.extract(e,d)
        results={}
        for k,root in [('baseline',d/'VNVoice'),('candidate',ROOT)]:
            dest=d/(k+'.json');subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(Path(a.wav).resolve()),str(dest),k],env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONUTF8='1'),cwd=root,check=True)
            cases=json.loads(dest.read_text(encoding='utf-8'))
            results[k]=dict(cases=cases,correct=sum(c['expected']==c['inserted'] for c in cases),true_recovered=sum(c['expected'] and c['inserted'] for c in cases),false_recovered=sum(not c['expected'] and c['inserted'] for c in cases),whisper_calls=sum(c['whisper_calls'] for c in cases),decoded_seconds=sum(c['decoded_seconds'] for c in cases))
        report=dict(note=__doc__,source_wav_sha256=hashlib.sha256(Path(a.wav).read_bytes()).hexdigest(),results=results)
        dest=Path(a.output);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        for k,v in results.items():print(k,{a:b for a,b in v.items() if a!='cases'},[(x['name'],x['inserted']) for x in v['cases']])
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(*sys.argv[2:])
    else:main()
