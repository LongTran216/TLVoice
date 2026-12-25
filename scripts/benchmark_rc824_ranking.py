import sys,types,zipfile,glob,wave,tempfile,time,statistics
import numpy as np
from vnvoice.recovery_policy import rank_evidence_groups
from vnvoice.background_intelligence import clear_profile_cache
z=zipfile.ZipFile(sys.argv[1]); m=types.ModuleType('vnvoice._rc823_policy');sys.modules[m.__name__]=m;exec(z.read('VNVoice/src/vnvoice/recovery_policy.py'),m.__dict__)
r=np.random.default_rng(24); t=np.arange(640)/16000
n=40; groups=[(i*3000,(i+1)*3000,[(i*3000+j*1000,i*3000+(j+1)*1000) for j in range(3)]) for i in range(n)]
x=np.concatenate([.1*np.sin(2*np.pi*f*t) for f in r.choice([300,650,1200,2200,3600],n*3*25)])
with tempfile.TemporaryDirectory() as d:
 p=d+'/a.wav'
 with wave.open(p,'wb') as f:f.setparams((1,2,16000,0,'NONE',''));f.writeframes((x*32767).astype('<i2').tobytes())
 results=[[],[]]; outputs=[]
 for i in range(7):
  for j,fn in enumerate([m.rank_evidence_groups,rank_evidence_groups]):
   clear_profile_cache()
   with wave.open(p,'rb') as f:
    start=time.perf_counter();out=fn(groups,f);results[j].append((time.perf_counter()-start)*1000)
   outputs.append(out)
 assert all(o==outputs[0] for o in outputs)
 print('40 groups, 120 seconds synthetic PCM, 7 cold-cache runs, median ms:',*[round(statistics.median(a),3) for a in results])
