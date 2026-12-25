"""Native PCM schedule benchmark, with deterministic synthetic TTS (no AI model)."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import numpy as np
import soundfile as sf
from vnvoice import __version__, service, subtitle_dubbing as dub, narration_content_cache as cache
from vnvoice.video_tools import Cue


def benchmark():
    rate=24000
    n=24
    frames=24012  # exactly 1000.5 ms
    expected_frames=n*frames
    cues=[Cue(i*1000,i*1000+1000,str(i)) for i in range(n)]
    pcm=[np.full(frames, 1000+i*100, dtype=np.int16) for i in range(n)]
    expected=np.concatenate(pcm)
    old_synth=service.synthesize
    old_digest=cache.digest_file
    calls=[]
    def synth(text, output, **kwargs): sf.write(output,pcm[int(text)],rate,subtype='PCM_16')
    def digest(path, cancel=None):
        calls.append(Path(path).stat().st_size)
        return old_digest(path,cancel)
    service.synthesize=synth
    cache.digest_file=digest
    result={'version':__version__, 'fixture':'24 synthetic 1000.5-ms PCM clips; no model inference', 'expected_frames':expected_frames}
    try:
        with TemporaryDirectory(prefix='vnvoice-natural-bench-') as folder:
            root=Path(folder); out=root/'out.wav'
            for label,duration in [('exact',expected_frames//24),('slack',expected_frames//24+50)]:
                report={}; start=perf_counter()
                try:
                    dub.render_subtitle_dubbing(cues,str(out),target_duration_ms=duration,alignment_mode='natural_no_overlap',timing_out=report)
                except ValueError as exc:
                    result[label]={'accepted':False,'error':str(exc),'seconds':perf_counter()-start}
                    continue
                actual,sr=sf.read(out,dtype='int16')
                spans=[r['timing_authority']['sample_span'] for r in report['rows']]
                concatenated=np.concatenate([actual[s['start_frame']:s['end_frame']] for s in spans])
                result[label]={'accepted':True,'seconds':perf_counter()-start,'output_frames':len(actual),
                               'inserted_gap_frames':spans[-1]['end_frame']-spans[0]['start_frame']-expected_frames,
                               'speech_pcm_identical':bool(np.array_equal(concatenated,expected)),
                               'last_sample_end':spans[-1]['end_frame']}
            reference=root/'ref.wav'; sf.write(reference,np.full(rate*8,2000,dtype=np.int16),rate,subtype='PCM_16')
            start=perf_counter()
            hashes=[cache.reference_fingerprint(reference) for _ in range(30)]
            result['reference']={'calls':30,'full_hashes':len(calls),'hashed_bytes':sum(calls),'seconds':perf_counter()-start,
                                 'file_bytes':reference.stat().st_size,'all_hashes_equal':len(set(hashes))==1}
    finally:
        service.synthesize=old_synth
        cache.digest_file=old_digest
    return result


if __name__=='__main__':
    data=benchmark()
    text=json.dumps(data,ensure_ascii=False,indent=2)
    print(text)
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(text+'\n',encoding='utf-8')
