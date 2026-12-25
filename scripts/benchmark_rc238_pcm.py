"""Compare the RC237 FFmpeg normalization command with the RC238 PCM path."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import tempfile
import time
import numpy as np
import soundfile as sf
from vnvoice.subtitle_dubbing import run_audio_filter
from vnvoice.runtime_diagnostics import require_executable


def benchmark(repetitions=9):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        src, dst = root/'source.wav', root/'output.wav'
        samples = (np.sin(np.arange(24000*3)*.08)*12000).astype('int16')
        sf.write(src,samples,24000)
        old,new=[],[]
        exe=require_executable('ffmpeg')
        for _ in range(repetitions):
            start=time.perf_counter()
            subprocess.run([exe,'-hide_banner','-loglevel','error','-nostdin','-y','-i',str(src),'-af','atempo=1.000000','-ar','24000','-ac','1','-c:a','pcm_s16le',str(dst)],check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            old.append((time.perf_counter()-start)*1000)
            old_frames=sf.info(dst).frames
            start=time.perf_counter()
            run_audio_filter(src,dst,1.,24000)
            new.append((time.perf_counter()-start)*1000)
            if src.read_bytes()!=dst.read_bytes(): raise RuntimeError('PCM output not byte-identical')
        a,b=statistics.median(old),statistics.median(new)
        return {'fixture':'3-second synthetic mono PCM16 WAV 24 kHz; old FFmpeg command vs RC238 direct path','repetitions':repetitions,'baseline_ms':a,'rc238_ms':b,'baseline_output_frames':old_frames,'rc238_output_frames':sf.info(dst).frames,'input_frames':len(samples),'rc238_byte_identical':True,'baseline_trials_ms':old,'rc238_trials_ms':new,'speedup':a/b}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,required=True); p.add_argument('--repetitions',type=int,default=9); args=p.parse_args()
    if not 1<=args.repetitions<=100: p.error('repetitions must be 1..100')
    result=benchmark(args.repetitions); args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
