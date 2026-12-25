"""Controlled A/B on real user PCM. Whisper outputs and VAD are SCRIPTED
to isolate admission and retry-policy behavior, not actual ASR accuracy."""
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
    definitions=[('crossing_segment_clear_words',True),('different_text',False),('word_crosses_core',False),('weak_word',False),('no_native_words',False),('timing_disagreement',False),('unchanged_isolated_success',True),('context_complete_row',True),('budget_exhaustion',False)]
    for i,(name,expected) in enumerate(definitions):
        with tempfile.TemporaryDirectory() as tmp:
            clip=Path(tmp)/'clip.wav'
            with wave.open(str(path),'rb') as f:
                assert f.getparams()[:3]==(1,2,16000)
                f.setpos((10+i*19)*16000);data=f.readframes(12*16000)
            assert len(data)==12*32000 and any(data)
            with wave.open(str(clip),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(data)
            old=[row(2,3,[w(2,3,'前')]),row(4,5,[w(4,5,'后')])]
            good=[row(.04,2.15,[w(.04,.55,'前'),w(.65,1.55,'中'),w(1.65,2.15,'后')])]
            raw=good;confirm=good
            if name=='different_text':confirm=[row(.04,2.15,[w(.04,.55,'前'),w(.65,1.55,'错'),w(1.65,2.15,'后')])]
            if name=='word_crosses_core':raw=confirm=[row(.04,2.15,[w(.04,.55,'前'),w(.57,1.55,'中'),w(1.65,2.15,'后')])]
            if name=='weak_word':raw=confirm=[row(.04,2.15,[w(.04,.55,'前'),w(.65,1.55,'中',.2),w(1.65,2.15,'后')])]
            if name=='no_native_words':raw=confirm=[row(.04,2.15,[],'前中后')]
            if name=='timing_disagreement':confirm=[row(.04,2.15,[w(.04,.55,'前'),w(.82,1.55,'中'),w(1.65,2.15,'后')])]
            if name=='context_complete_row':raw=confirm=[row(.65,1.55,[w(.65,1.55,'中')])]
            class Model:
                def __init__(self):self.calls=[];self.context_calls=0
                def transcribe(self,audio,**kwargs):
                    sec=len(audio)/16000;self.calls.append(sec)
                    if sec>1.1:
                        self.context_calls+=1
                        return (raw if self.context_calls==1 else confirm),S(language='zh')
                    if name=='unchanged_isolated_success' or (name=='context_complete_row' and self.context_calls):
                        return [row(.05,.95,[w(.05,.95,'中')])],S(language='zh')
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
                              unresolved=report['unresolved'],pending=len(pending),context_native_candidates=report.get('context_native_candidates',0),
                              context_native_recovered=report.get('context_native_recovered',0),source_pcm_start_seconds=10+i*19,
                              source_pcm_sha256=hashlib.sha256(data).hexdigest()))
    Path(out).write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('wav');p.add_argument('baseline_zip');p.add_argument('--output',default=str(ROOT/'reports/rc1071_context_regression.json'));a=p.parse_args()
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
