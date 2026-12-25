import sys,tempfile,time,statistics
from pathlib import Path
import numpy as np,soundfile as sf
from vnvoice import subtitle_dubbing as d,service
rate=24000
x=np.r_[np.zeros(rate,dtype=np.int16),np.full(rate*8,8000,dtype=np.int16),np.zeros(rate,dtype=np.int16)]
service.synthesize=lambda text,out,**kw:sf.write(out,x,rate)
with tempfile.TemporaryDirectory() as t:
 root=Path(t); src=root/'source.wav'; sf.write(src,np.full(rate*30,.2),rate)
 times=[]
 for i in range(7):
  folder=root/str(i); folder.mkdir(); start=time.perf_counter()
  for j in range(20):
   result,status=d.retry_fragmented_speech('Xin chào, chúng ta đi thôi!','',src,folder,j,1,rate)
   assert status=='shorter'
  times.append(time.perf_counter()-start)
 print(statistics.median(times),sum(p.stat().st_size for p in folder.glob('*_raw.wav')),sum(p.stat().st_size for p in folder.glob('*_trim.wav')))
