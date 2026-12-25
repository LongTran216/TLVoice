"""Actual WAV export, deterministic synthetic TTS, no model speed claim."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from time import perf_counter
import numpy as np
import soundfile as sf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    import sys
    sys.path.insert(0, str(args.source_root.resolve()/'src'))
    import os
    with tempfile.TemporaryDirectory(prefix='vnvoice-voice-benchmark-') as folder:
        os.environ['VNVOICE_DATA_DIR'] = str(Path(folder)/'data')
        from vnvoice import __version__, service, subtitle_dubbing as d
        from vnvoice.db import init_db
        from vnvoice.video_tools import Cue
        init_db()
        rate=24000; n=120; frames=24012; calls=[]
        clip=np.full(frames,1000,dtype=np.int16)
        def synth(text,path,**kwargs):
            calls.append(text); sf.write(path,clip,rate)
        service.synthesize=synth
        out=Path(folder)/'audio.wav'; report={}
        start=perf_counter()
        d.render_subtitle_dubbing([Cue(i,i+1,'câu thử') for i in range(n)],str(out),timing_out=report)
        seconds=perf_counter()-start
        data,_=sf.read(out,dtype='int16')
        speech=data[data!=0]
        expected=n*frames+rate//4
        print(json.dumps(dict(version=__version__,cues=n,frames_per_clip=frames,synthesis_calls=len(calls),output_frames=len(data),expected_frames=expected,extra_silence_frames=len(data)-expected,extra_silence_ms=(len(data)-expected)*1000/rate,nonzero_frames=len(speech),speech_sha256=hashlib.sha256(speech.astype('<i2').tobytes()).hexdigest(),output_sha256=hashlib.sha256(data.astype('<i2').tobytes()).hexdigest(),elapsed_seconds=seconds),indent=2))

if __name__=='__main__': main()
