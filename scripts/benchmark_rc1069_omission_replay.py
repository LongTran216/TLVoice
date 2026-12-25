"""A/B controlled workflow replay using actual user PCM excerpts, scripted
Whisper and CTC results and scripted VAD. No actual transcription, WER, VAD
or real model performance claims. Cases explicitly test insertion admission and a fixed three-call budget.
"""
import argparse,hashlib,json,os,subprocess,sys,tempfile,wave,zipfile
from pathlib import Path
from types import SimpleNamespace as S
ROOT=Path(__file__).resolve().parents[1]

def w(a,b,t,p=.96):return S(start=a,end=b,word=t,probability=p)
def row(a,b,words,t=None):return S(start=a,end=b,text=t if t is not None else ''.join(x.word for x in words),words=words,avg_logprob=-.1,no_speech_prob=.05,compression_ratio=1.)
def worker(path,out,variant):
    from vnvoice.pipeline_recovery import recover_selectively
    from vnvoice.omission_recovery import recover_omissions
    from vnvoice.video_tools import Cue
    cases=[]
    for i,(name,expected) in enumerate([('anchored_long',True),('anchored_240ms',True),('displaced_words',False),('no_native_words',False),('ambiguous_repeat',False),('low_insert_probability',False),('different_text',False),('no_vad_in_hole',False)]):
        end=.94 if name=='anchored_240ms' else 1.2
        first='好' if name=='ambiguous_repeat' else '你'
        add='好' if name=='ambiguous_repeat' else '快'
        old=row(2,4,[w(2,2.7,first),w(2+end,4,'走')])
        a=[row(0,2,[w(0,.7,first),w(.72,end-.02,add,.12 if name=='low_insert_probability' else .96),w(end,2,'走')])]
        b=a
        if name=='displaced_words':a=b=[row(0,2,[w(0,.3,first),w(.3,.65,add),w(end,2,'走')])]
        elif name=='no_native_words':a=b=[row(0,2,[],first+add+'走')]
        elif name=='different_text':b=[row(0,2,[w(0,.7,first),w(.75,1.15,'慢'),w(end,2,'走')])]
        spans=[(32000,64000)] if name!='no_vad_in_hole' else [(32000,43200),(51200,64000)]
        class Model:
            calls=0
            def transcribe(self,audio,**kwargs):
                self.calls+=1
                return (a if self.calls==1 else b),S(language='zh')
        with tempfile.TemporaryDirectory() as t:
            clip=Path(t)/'clip.wav'
            with wave.open(str(path),'rb') as f:
                assert f.getparams()[:3]==(1,2,16000)
                f.setpos((i*18+12)*16000); data=f.readframes(12*16000)
            assert len(data)==12*32000 and any(data)
            with wave.open(str(clip),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(data)
            model=Model()
            raw,report=recover_selectively(model,clip,[old],'zh',12.,{'beam_size':3},spans,high_recall=True,internal_audit=True,**({"omission_preflight":True} if variant=="candidate" else {}))
            assert raw==[old]
            cue=Cue(2000,4000,old.text,speaker='A',x=123,y=456)
            ctc_calls=[]
            def ctc(pcm,text):ctc_calls.append(text);return (10,1990)
            final=recover_omissions([cue],clip,report,ctc)
            assert (final[0].start_ms,final[0].end_ms,final[0].speaker,final[0].x,final[0].y)==(2000,4000,'A',123,456)
            cases.append(dict(name=name,expected_insert=expected,inserted=final[0].text!=cue.text,final_text=final[0].text,whisper_calls=model.calls,ctc_calls=len(ctc_calls),decoded_seconds=report['decoded_seconds'],review=report['possible_omissions'],native_confirmed=report.get('native_insertion_confirmed',0),early_skipped_confirmations=report.get('omission_preflight_skipped_confirmations',0),source_pcm_start_seconds=i*18+12,source_pcm_sha256=hashlib.sha256(data).hexdigest()))
    Path(out).write_text(json.dumps(dict(cases=cases,budget=budget_case(path,variant)),ensure_ascii=False,indent=2),encoding='utf-8')

def budget_case(path,variant):
    import numpy as np
    from vnvoice.pipeline_recovery import recover_selectively
    from vnvoice.inference_director import InferenceDirector
    from vnvoice.omission_recovery import recover_omissions
    from vnvoice.video_tools import Cue
    with tempfile.TemporaryDirectory() as t:
        clip=Path(t)/'budget.wav'
        with wave.open(str(path),'rb') as f:
            f.setpos(160*16000);data=f.readframes(20*16000)
        with wave.open(str(clip),'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes(data)
        pcm=np.frombuffer(data,dtype='<i2').astype('float32')/32768
        refs=[pcm[2*16000:4*16000],pcm[6*16000:8*16000]]
        assert all(np.linalg.norm(r)>0 for r in refs)
        def match(audio):
            scores=[abs(float(np.dot(audio,r)))/(float(np.linalg.norm(audio))*float(np.linalg.norm(r))+1e-12) for r in refs]
            return int(np.argmax(scores))
        bad=[row(0,2,[],'你快走')]
        good=[row(0,2,[w(0,.7,'你'),w(.75,1.12,'快'),w(1.2,2,'走')])]
        class Model:
            calls=[]
            def transcribe(self,audio,**kwargs):
                j=match(audio);self.calls.append(j)
                return (bad if j==0 else good),S(language='zh')
        model=Model();budget=InferenceDirector(20,high_recall=True)
        budget.report.update(call_limit=3,audio_limit=6.)
        old=[row(x,x+2,[w(x,x+.7,'你'),w(x+1.2,x+2,'走')]) for x in (2,6)]
        raw,report=recover_selectively(model,clip,old,'zh',20.,{'beam_size':3},[(32000,64000),(96000,128000)],high_recall=True,internal_audit=True,inference=budget,**({'omission_preflight':True} if variant=='candidate' else {}))
        assert raw==old
        cues=[Cue(x*1000,(x+2)*1000,'你走',speaker='A') for x in (2,6)]
        final=recover_omissions(cues,clip,report,lambda *_:(10,1990))
        assert [(c.start_ms,c.end_ms,c.speaker) for c in final]==[(c.start_ms,c.end_ms,c.speaker) for c in cues]
        return dict(call_limit=3,actual_calls=len(model.calls),decoded_seconds=budget.report['audio_seconds'],decode_region_order=model.calls,accepted=[c.text for c in final],correct_insertions=int(final[1].text=='你快走'),false_insertions=int(final[0].text!='你走'),review=report['possible_omissions'],unresolved=report['unresolved'],source_pcm_sha256=hashlib.sha256(data).hexdigest())

def main():
    p=argparse.ArgumentParser();p.add_argument('wav');p.add_argument('baseline_zip');p.add_argument('--output',default=str(ROOT/'reports'/'rc1069_omission_replay.json'));a=p.parse_args()
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        with zipfile.ZipFile(a.baseline_zip) as z:
            for p in z.infolist():
                if p.filename.startswith('VNVoice/src/') and not p.is_dir():
                    if not (d/p.filename).resolve().is_relative_to(d.resolve()):raise ValueError('Unsafe archive')
                    z.extract(p,d)
        results={}
        for name,root in [('baseline',d/'VNVoice'),('candidate',ROOT)]:
            dest=d/(name+'.json')
            subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(Path(a.wav).resolve()),str(dest),name],env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONUTF8='1'),cwd=root,check=True)
            result=json.loads(dest.read_text(encoding='utf-8'));cases=result['cases']
            results[name]=dict(cases=cases,budget=result['budget'],correct=sum(c['inserted']==c['expected_insert'] for c in cases),true_insertions=sum(c['expected_insert'] and c['inserted'] for c in cases),false_insertions=sum(not c['expected_insert'] and c['inserted'] for c in cases),whisper_calls=sum(c['whisper_calls'] for c in cases),ctc_calls=sum(c['ctc_calls'] for c in cases),decoded_seconds=sum(c['decoded_seconds'] for c in cases))
        report=dict(note=__doc__,source_wav_sha256=hashlib.sha256(Path(a.wav).read_bytes()).hexdigest(),results=results)
        Path(a.output).parent.mkdir(parents=True,exist_ok=True);Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({k:{x:y for x,y in v.items() if x!='cases'} for k,v in results.items()},indent=2))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':worker(*sys.argv[2:])
    else:main()
