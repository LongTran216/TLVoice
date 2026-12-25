"""Measure isolated PCM preparation, not model inference, on a user-owned media file.

From VNVoice root: set PYTHONPATH=src; python scripts/benchmark_rc564_processing.py source.mp4
Uses a temporary cache and writes no files beside the source. FFmpeg required.
"""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from time import perf_counter

from vnvoice.decoded_audio_cache import prepare_audio


def run(source):
    source=Path(source).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='vnvoice_pcm_bench_') as d:
        root=Path(d)
        results={}
        digests=[]
        for label,cache in [('separate',None),('shared',root/'cache')]:
            times=[]; hits=[]; reports=[]
            for i in range(2):
                target=root/f'{label}-{i}.wav'
                started=perf_counter()
                report=prepare_audio(source,target,checkpoint_dir=cache)
                times.append(round(perf_counter()-started,6))
                hits.append(bool(report.get('cache_hit')))
                reports.append(bool(report.get('recovered')))
                with target.open('rb') as f:
                    digests.append(hashlib.file_digest(f,'sha256').hexdigest())
                target.unlink()
            results[label]={'seconds_per_call':times,'total_seconds':round(sum(times),6),'cache_hits':sum(hits),'recovered':any(reports),'decode_requests':2-sum(hits)}
        results['pcm_byte_equal']=len(set(digests))==1
        results['note']='One cold-cache pair per mode; filesystem warm-up and media type affect timing. Decode requests are not FFmpeg subprocess counts for recovered AAC. No inference or RAM measurement.'
        return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',help='Existing video/audio file')
    print(json.dumps(run(parser.parse_args().source),ensure_ascii=False,indent=2))
