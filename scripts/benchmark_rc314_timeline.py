"""Same-process microbenchmark of RC313 algorithms vs RC314, not GUI FPS."""
import json
import random
import statistics
import time
import numpy as np
from vnvoice.timeline_math import WaveformGeometryCache, CueViewportIndex, pixel_waveform, waveform_layers
from vnvoice.timeline_media import _accumulate_peaks


def median(fn, repeats=5):
    times=[]
    for _ in range(repeats):
        t=time.perf_counter(); fn(); times.append(time.perf_counter()-t)
    return statistics.median(times)


def main():
    rng=random.Random(314)
    overview=[rng.random() for _ in range(256)]
    detail=[rng.random() for _ in range(4096)]
    duration,zoom,offset,width,left=180000,8,30000,1440,184
    region=(30000,52500)
    scale=max(1,width-left-2)*zoom/max(1,duration)
    args=(overview,detail,region,duration,zoom,offset,width,left)
    def original():
        return tuple(pixel_waveform(waveform_layers(overview,detail,region,duration,zoom,offset,offset+(width-left+1)/scale),lambda t:left+(t-offset)*scale,left,width))
    cache=WaveformGeometryCache()
    assert original()==cache.points(*args)
    def old_frames():
        for _ in range(300): original()
    def new_frames():
        for _ in range(300): cache.points(*args)
    cues=[(i,i*800,i*800+700,'line','') for i in range(30000)]
    rows=[rng.randrange(len(cues)) for _ in range(1000)]
    idx=CueViewportIndex(cues)
    def old_rows(): return [next((c for c in cues if c[0]==r),None) for r in rows]
    def new_rows(): return [idx.by_row(r) for r in rows]
    assert old_rows()==new_rows()
    samples=np.random.default_rng(314).integers(-32768,32768,180*4000,dtype=np.int16)
    chunks=[samples[i:i+4096].astype('<i2').tobytes() for i in range(0,len(samples),4096)]
    def pcm(array):
        index=0
        for chunk in chunks: index=_accumulate_peaks(array,chunk,index,len(samples))
        return list(array)
    assert pcm([0.]*4096)==pcm(np.zeros(4096,dtype=np.float64))
    result={
        'environment':'same process; synthetic data; no Qt paint time',
        'geometry_300_repaints':{'rc313_seconds':median(old_frames),'rc314_seconds':median(new_frames)},
        'lookup_1000_of_30000_rows':{'rc313_seconds':median(old_rows),'rc314_seconds':median(new_rows),'index_build_seconds':median(lambda:CueViewportIndex(cues))},
        'pcm_180s_4096_bins':{'rc313_seconds':median(lambda:pcm([0.]*4096)),'rc314_seconds':median(lambda:pcm(np.zeros(4096,dtype=np.float64)))},
        'outputs_identical':True,
    }
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
