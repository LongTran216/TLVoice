"""Deterministic diagnostic only: derives speech/noise variants from bundled EN audio."""
import argparse,json,wave
from pathlib import Path
import numpy as np
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    fixture=Path(__file__).resolve().parents[1]/'tests/media/rc52/narration.wav'
    with wave.open(str(fixture),'rb') as f:
        params=f.getparams();x=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768
    assert params.nchannels==1 and params.framerate==16000 and params.sampwidth==2
    rng=np.random.default_rng(1086);t=np.arange(len(x))/16000
    noise=rng.normal(0,.007,len(x))
    tone=.015*np.sin(2*np.pi*440*t)+.008*np.sin(2*np.pi*120*t)
    variants=[('clean',x),('quiet',x*.035),('quiet_noise',x*.075+noise),('tone_noise',x*.12+tone+noise)]
    labels=[(0,1500,500,960,'Wait here.'),(1500,4200,1800,2791,'We need to move now.'),(7500,11000,8500,9548,'I will see you tomorrow.')]
    cases=[]
    for name,y in variants:
        dst=a.output/(name+'.wav')
        with wave.open(str(dst),'wb') as f:f.setparams(params);f.writeframes((np.clip(y,-1,.999)*32768).astype('<i2').tobytes())
        cases.append(dict(id=name,language='en',audio=dst.name,regions=[dict(start_ms=a,end_ms=b,speech_start_ms=c,speech_end_ms=d,text=text) for a,b,c,d,text in labels]))
    dst=a.output/'negative.wav'
    with wave.open(str(dst),'wb') as f:f.setparams(params);f.writeframes((np.concatenate((np.zeros(16000),tone[:32000],noise[:32000]))*32768).astype('<i2').tobytes())
    cases.append(dict(id='negative',language='en',audio=dst.name,regions=[dict(start_ms=a,end_ms=b,text='',negative=True) for a,b in [(0,1000),(1000,3000),(3000,5000)]]))
    (a.output/'manifest.json').write_text(json.dumps(cases,indent=2),encoding='utf-8')
if __name__=='__main__':main()
