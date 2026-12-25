import tempfile, pathlib, time, numpy as np, soundfile as sf, hashlib
from vnvoice import service, subtitle_dubbing as d
from vnvoice.video_tools import Cue
pcm=.2*np.sin(np.arange(48000)*.04)
service.synthesize=lambda text,out,**kw: sf.write(out,pcm,24000)
original=d.run_audio_filter
calls=[]
def counted(*a,**kw):
    calls.append(a[2]); return original(*a,**kw)
d.run_audio_filter=counted
with tempfile.TemporaryDirectory() as folder:
    p=pathlib.Path(folder); ref=p/'ref.wav'; out=p/'out.wav'; cues=[]; start=0
    for i in range(20):
        cues.append(Cue(start,start+1600,'same')); start+=1800+10*i
    sf.write(ref,np.tile(pcm,25),24000)
    t=time.perf_counter(); report={}
    d.render_subtitle_dubbing(cues,str(out),target_duration_ms=start,prosody_source=str(ref),alignment_mode='strict',timing_out=report,checkpoint_dir=p/"cache")
    print('filter_calls',len(calls),'seconds',round(time.perf_counter()-t,4),'sha256',hashlib.sha256(out.read_bytes()).hexdigest(),'cross_capacity',report.get('fit_cross_capacity_reuses',0))
