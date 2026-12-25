"""Acoustic waveform A/B with known added tonal interference, no ASR.
Uses bundled English speech, not Chinese/Vietnamese film or ground truth timing.
"""
import argparse,json,time,wave,statistics
from pathlib import Path
import numpy as np
from vnvoice.contextual_denoise import attenuate,coherent_background

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    path=Path(__file__).resolve().parents[1]/'tests/media/rc52/narration.wav'
    with wave.open(str(path),'rb') as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(16000,1,2)
        samples=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768
    rows=[]
    for lo,hi in [(8000,24000),(8000,48000),(24000,48000),(100000,140000)]:
        for scale in [.25,.5,1.]:
            x=samples[lo:hi]*scale
            t=np.arange(-6400,len(x)+6400)/16000
            tone=(.12*np.sin(2*np.pi*330*t)+.08*np.sin(2*np.pi*660*t+.6)+.04*np.sin(2*np.pi*990*t+1)).astype(np.float32)
            y=x+tone[6400:-6400]
            def snr(v):return float(10*np.log10(np.sum(x*x)/np.sum((v-x)**2)))
            row=dict(start_sample=lo,end_sample=hi,scale=scale,raw_snr_db=snr(y))
            for name,fn in [('wiener',attenuate),('coherent',coherent_background)]:
                fn(y,tone[:6400],tone[-6400:])  # warm up imports
                times=[]
                for _ in range(3):
                    start=time.perf_counter();z=fn(y,tone[:6400],tone[-6400:]);times.append(time.perf_counter()-start)
                row[name+'_seconds']=statistics.median(times)
                assert z.shape==y.shape and np.isfinite(z).all()
                row[name+'_snr_db']=snr(z)
            rows.append(row)
    result=dict(scope='synthetic stationary three-tone interference added to bundled recorded/synthetic English fixture; signal-domain SNR only, no ASR, no music separation',rows=rows,mean={k:float(np.mean([r[k] for r in rows])) for k in ('raw_snr_db','wiener_snr_db','coherent_snr_db','wiener_seconds','coherent_seconds')})
    a.output.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result['mean'],indent=2))
if __name__=='__main__':main()
