"""Deterministic PCM fixture, not a real-model speed or speech-quality benchmark."""
import json
import tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from vnvoice import __version__, service, subtitle_dubbing as dubbing
from vnvoice.video_tools import Cue


def main():
    rate=24000
    pcm=np.r_[np.zeros(1200),np.full(10800,.15),np.zeros(12000)]
    original=service.synthesize
    calls=[]
    def fake(text,output,**kwargs):
        calls.append(text)
        sf.write(output,pcm,rate)
    service.synthesize=fake
    result={'version':__version__, 'scope':'synthetic PCM, no real TTS'}
    try:
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'track.wav'
            cues=[Cue(0,750,'one'),Cue(750,1500,'two')]
            for duration in (1500,2200):
                options=dict(target_duration_ms=duration,alignment_mode='natural_no_overlap')
                review=dubbing.render_subtitle_dubbing(cues,str(path),review_only=True,verify_fit=True,**options)
                row={'review_starts_ms':[r['start_ms'] for r in review['rows']],
                     'blocked_rows':[r['row'] for r in review['rows'] if r['status']=='review'],
                     'tail_removed_frames':review.get('natural_tail_removed_frames',0)}
                timing={}
                try:
                    dubbing.render_subtitle_dubbing(cues,str(path),timing_out=timing,**options)
                    x,_=sf.read(path,dtype='int16')
                    row.update(export='ok',frames=len(x),nonzero_frames=int(np.count_nonzero(x)),
                               starts_ms=[r['start_ms'] for r in timing['rows']],
                               actual_speed=[r['actual_speed'] for r in timing['rows']])
                except ValueError as exc:
                    row.update(export='blocked',reason=str(exc))
                result[str(duration)]=row
    finally:
        service.synthesize=original
    result['synthesis_calls']=len(calls)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
