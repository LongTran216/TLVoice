"""Reproducible native FFmpeg shared-PCM workflow benchmark (no AI models)."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import tempfile
from time import perf_counter
from vnvoice.runtime_diagnostics import configure_ffmpeg, require_executable
from vnvoice.decoded_audio_cache import prepare_audio


def run(seconds=60, repeats=3):
    configure_ffmpeg()
    results=[]
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder); source=root/'source.mp4'
        subprocess.run([require_executable('ffmpeg'),'-nostdin','-v','error','-f','lavfi','-i',f'sine=frequency=440:sample_rate=44100:duration={seconds}', '-c:a','aac','-b:a','128k',str(source)],check=True)
        for i in range(repeats):
            row={}
            for label,cache in [('uncached',None),('shared',root/f'cache-{i}')]:
                t=perf_counter(); hashes=[]; hits=[]
                for stage in ('asr','emotion','speaker'):
                    target=root/f'{stage}.wav'; report=prepare_audio(source,target,checkpoint_dir=cache)
                    hits.append(bool(report.get('cache_hit')))
                    hashes.append(hashlib.sha256(target.read_bytes()).hexdigest())
                row[label]={'seconds':perf_counter()-t,'hits':hits,'hashes':hashes}
            assert len(set(row['uncached']['hashes']+row['shared']['hashes']))==1
            assert row['shared']['hits']==[False,True,True]
            results.append(row)
    return {'duration_seconds':seconds,'repeats':repeats,'median_seconds':{k:statistics.median(r[k]['seconds'] for r in results) for k in ('uncached','shared')},'runs':results,'scope':'Three sequential PCM preparations, real FFmpeg, synthetic AAC, no inference; shared cache existed before RC317.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=60);p.add_argument('--repeats',type=int,default=3);a=p.parse_args()
    print(json.dumps(run(a.seconds,a.repeats),indent=2))
