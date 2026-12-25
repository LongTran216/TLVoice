import tempfile, subprocess, pathlib, time, json, statistics
from vnvoice.long_video_composer import ComposeOptions, compose_long_video, _video_args, _probe
from vnvoice.resource_runtime import cpu_budget
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td); v=p/'video.mp4'; a=p/'audio.wav'
 def ff(*args): subprocess.run(['ffmpeg','-v','error','-y',*args],check=True,timeout=180)
 ff('-f','lavfi','-i','testsrc2=size=640x360:rate=24','-t','2','-threads','4','-c:v','libx264','-crf','20',str(v))
 ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','12',str(a))
 opts=ComposeOptions(); small=ComposeOptions(width=854,height=480,fps=15,crf=27,preset='slow',audio_kbps=80)
 results=[]
 for kind,option in [('full_reencode',opts),('cycle_copy',opts),('small_profile',small)]:
  measurements=[]; sizes=[]
  for n in range(1):
   out=p/f'{kind}{n}.mp4'; t=time.monotonic()
   if kind=='full_reencode':
    ff('-filter_threads',str(cpu_budget(4)),'-threads',str(cpu_budget(4)),'-stream_loop','-1','-i',str(v),'-i',str(a),'-map','0:v:0','-map','1:a:0',*_video_args(option),'-c:a','aac','-b:a',f'{option.audio_kbps}k','-ac','1','-ar','48000','-t','12','-movflags','+faststart',str(out))
   else: r=compose_long_video([v],a,out,option)
   measurements.append(time.monotonic()-t); sizes.append(out.stat().st_size)
   info=_probe(out); assert len(info['streams'])==2
   out.unlink()
  results.append({'kind':kind,'seconds':measurements,'median_seconds':statistics.median(measurements),'median_bytes':statistics.median(sizes),'resolution':f'{option.width}x{option.height}','fps':option.fps,'crf':option.crf,'preset':option.preset})
 print(json.dumps({'fixture':'2s 640x360 24fps testsrc2, 12s sine WAV, 6 loops','cpu_threads':cpu_budget(4),'results':results},indent=2))
