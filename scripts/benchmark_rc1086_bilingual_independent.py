"""Paired local model benchmark on real recordings, controlled contamination.
Input JSON: rows lang/index/text/wav/sha256, WAVs relative to manifest.
No dataset access or downloads at runtime. All provenance stays local.
"""
import argparse,hashlib,json,os,time,wave
from pathlib import Path
import numpy as np
from benchmark_rc1086_selected_corpus import chars,words,distance
from vnvoice.chinese_asr import create_recognizer
from vnvoice.contextual_denoise import contextual_view
from vnvoice.independent_content import valid_text
from vnvoice.acoustic_rescue import vad_support
from vnvoice.dialogue_recovery import _pcm

def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def write_wav(path,x):
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','not compressed'));f.writeframes(np.round(np.clip(x,-.999,.999)*32767).astype('<i2').tobytes())
def read_wav(path):
    import soundfile as sf
    x,sr=sf.read(path,dtype='float32')
    if x.ndim==2:x=x.mean(axis=1)
    if sr!=16000:
        from scipy.signal import resample_poly
        from math import gcd
        g=gcd(sr,16000);x=resample_poly(x,16000//g,sr//g)
    return x
def make_case(x,mode,seed):
    rms=max(float(np.sqrt(np.mean(x*x))),1e-5)
    x=x*.055/rms
    peak=max(1.,float(np.max(np.abs(x)))/.7);x=x/peak
    n=len(x)+16000
    t=np.arange(n)/16000
    if mode=='clean':noise=np.zeros(n)
    else:
        rng=np.random.default_rng(seed)
        # Continuous stable multi-tone bed + broadband noise; not commercial music.
        noise=.35*rng.standard_normal(n)
        for k,hz in enumerate((110,165,220,330,440,660,990)):
            noise+=np.sin(2*np.pi*hz*t+k*.9)/(1+k*.35)
        noise=noise/max(np.sqrt(np.mean(noise**2)),1e-6)*np.sqrt(np.mean(x*x))*10**(4/20)
    signal=noise.copy()
    signal[8000:8000+len(x)]+=x
    return signal.astype(np.float32),500,500+len(x)//16

def score(ref,hyp,lang):
    a,b=chars(ref),chars(hyp);out=dict(ce=distance(a,b),cn=len(a))
    if lang=='vi':out.update(we=distance(words(ref),words(hyp)),wn=len(words(ref)))
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--zh-model',type=Path,required=True);p.add_argument('--vi-model',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--limit',type=int,default=20);p.add_argument('--whisper',type=Path);a=p.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    a.work.mkdir(parents=True,exist_ok=True)
    from vnvoice import resource_runtime as resources
    resources.set_worker_cpu_limit(4)
    records=json.loads(a.manifest.read_text());out=dict(schema=1,manifest_sha256=sha(a.manifest),model_hashes={},cases=[])
    for lang,engine,model in [('vi','zipformer-vi',a.vi_model),('zh','sensevoice',a.zh_model)]:
        from vnvoice.chinese_asr import model_files
        out['model_hashes'][lang]={n:sha(model/n) for n in model_files(engine)}
        recognizer=create_recognizer(engine,lang,model)
        for row in [v for v in records if v['lang']==lang][:a.limit]:
            path=a.manifest.parent/row['wav'];assert sha(path)==row['sha256']
            x=read_wav(path)
            if not 200<=len(x)//16<=25000:continue
            for mode in ['clean','noise']:
                audio,start,end=make_case(x,mode,row['index']);w=a.work/f"{lang}_{row['index']}_{mode}.wav";write_wav(w,audio)
                with wave.open(str(w),'rb') as f:
                    raw=_pcm(f,start*16,end*16)
                    t=time.perf_counter();processed,route=contextual_view(f,start,end);preprocess=time.perf_counter()-t
                # Compare equal numbers of independent decoder calls, with same PCM source.
                record=dict(lang=lang,index=row['index'],source_sha256=row['sha256'],audio_sha256=sha(w),reference=row['text'],seconds=len(raw)/16000,mode=mode,route=route,preprocess_seconds=preprocess)
                for label,view in [('raw',raw),('adaptive',processed)]:
                    t=time.perf_counter();s=recognizer.create_stream();s.accept_waveform(16000,view);recognizer.decode_stream(s)
                    hyp=valid_text(s.result,engine,raw)
                    record[label]=dict(hyp=hyp,elapsed=time.perf_counter()-t,**score(row['text'],hyp,lang))
                out['cases'].append(record);print(lang,row['index'],mode,route,record['raw']['ce'],record['adaptive']['ce'],flush=True)
        del recognizer
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
