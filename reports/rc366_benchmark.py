import tempfile,wave,json,sys,time
from pathlib import Path
import numpy as np
from types import SimpleNamespace
from vnvoice import __version__
from vnvoice.deep_gap_recovery import recover_residual
class Model:
 def __init__(self): self.calls=0; self.samples=0
 def transcribe(self,audio,**opts):
  self.calls+=1; self.samples+=len(audio); return iter([]),SimpleNamespace(language='zh')
for name,step in [('nearby',600),('dispersed',2700)]:
 regions=[(1000+i*step,1500+i*step) for i in range(65)]
 end=regions[-1][1]+1000
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'a.wav'
  with wave.open(str(p),'wb') as f:
   f.setparams((1,2,16000,0,'NONE','')); f.writeframes(np.full(end*16,1200,dtype='<i2').tobytes())
  m=Model()
  with wave.open(str(p),'rb') as f:
   out=recover_residual(m,f,regions,[],'zh',{'beam_size':5,'patience':1},**({'mode':'balanced'} if __version__.endswith('366') else {}))
  print(json.dumps(dict(version=__version__,scenario=name,regions=len(regions),calls=m.calls,seconds=m.samples/16000,report=out.deep_report)))
