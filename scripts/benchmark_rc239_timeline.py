"""Synthetic viewport and PCM kernel benchmark; no GUI or AI inference."""
import argparse,json,random,statistics,time
import numpy as np
from vnvoice.timeline_math import CueViewportIndex
from vnvoice.timeline_media import _accumulate_peaks


def old_accumulate(peaks, raw, index,total):
    samples=np.frombuffer(raw,dtype='<i2').astype(np.int32)
    if not samples.size:return index
    indices=np.minimum(len(peaks)-1,(np.arange(index,index+samples.size,dtype=np.int64)*len(peaks))//total)
    values=np.asarray(peaks,dtype=np.float64)
    np.maximum.at(values,indices,np.abs(samples)/32768.0)
    peaks[:]=values.tolist()
    return index+samples.size


def ms(fn,repeat=11):
    times=[]
    for _ in range(repeat):
        start=time.perf_counter(); fn();times.append((time.perf_counter()-start)*1000)
    return statistics.median(times)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output');args=p.parse_args()
    cues=[(i,i*1000,i*1000+900,'line','') for i in range(50000)]
    views=[(i*123000,i*123000+15000) for i in range(100)]
    index=CueViewportIndex(cues)
    def scan():return [[c for c in cues if c[1]<=b and c[2]>=a] for a,b in views]
    def indexed():return [index.visible(a,b) for a,b in views]
    assert scan()==indexed()
    raw=np.random.default_rng(239).integers(-32768,32768,4096,dtype=np.int16).astype('<i2').tobytes()
    def waveform(fn):
        peaks=[0.]*512;pos=0
        for _ in range(250):pos=fn(peaks,raw,pos,1024000)
        return peaks,pos
    assert waveform(old_accumulate)==waveform(_accumulate_peaks)
    results={}
    for label,a,b in [('100_viewports_50000_cues',scan,indexed),('250_pcm_chunks',lambda:waveform(old_accumulate),lambda:waveform(_accumulate_peaks))]:
        old,new=ms(a),ms(b);results[label]={'old_ms':old,'new_ms':new,'speedup':old/new,'reduction_pct':100*(1-new/old),'parity':True}
    results['index_build_ms']=ms(lambda:CueViewportIndex(cues))
    data=json.dumps(results,indent=2);print(data)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(data,encoding='utf-8')
if __name__=='__main__':main()
