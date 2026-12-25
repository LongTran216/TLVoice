import numpy as np
from time import perf_counter
from statistics import median
from vnvoice.subtitle_dubbing import occupied_mix_peak
rate=24000
track=np.zeros(rate*1800,dtype=np.float32)
spans=[]
for i in range(0,1800,30):
    a=i*rate; b=a+rate*3
    track[a:b]=.5; track[a+rate:b]+=.6
    spans.extend([(a,b),(a+rate,b)])
def old():
    return max(float(np.max(np.abs(track[i:i+rate*10]))) for i in range(0,len(track),rate*10))
def new(): return occupied_mix_peak(track,spans,rate*10)
assert old()==new()[0]
for name,fn in [('full',old),('occupied',new)]:
    times=[]
    for _ in range(7):
        t=perf_counter(); result=fn(); times.append(perf_counter()-t)
    print(name, 'median_ms',round(median(times)*1000,3),'result',result)
print('full_frames',len(track),'occupied_frames',new()[1])
