"""Reproducible native PCM / simulated ASR scheduler benchmark.
Run this script against either source version (set PYTHONPATH to its src).
No model inference speed or speech accuracy is measured.
"""
import json
import tempfile
import wave
from pathlib import Path
from types import SimpleNamespace as S

import numpy as np
from vnvoice import __version__
from vnvoice.inference_director import InferenceDirector
from vnvoice.pipeline_recovery import recover_selectively

RATE = 16000


class Engine:
    def __init__(self):
        self.calls = []

    def transcribe(self, audio, **kw):
        self.calls.append(kw['beam_size'])
        return iter([S(start=.05, end=.95, text='xin chào', avg_logprob=-.1,
                       no_speech_prob=.1, compression_ratio=1., words=[])]), None


def benchmark(distinct, cap):
    with tempfile.TemporaryDirectory() as folder:
        p = Path(folder)/'source.wav'
        clip = (3000*np.sin(np.arange(RATE)*.1)).astype('<i2')
        pcm = np.zeros(12*RATE, dtype='<i2')
        spans = [(i*RATE,(i+1)*RATE) for i in (1,3,5)]
        for n,(a,b) in enumerate(spans):
            pcm[a:b] = -clip if distinct and n==2 else clip
        with wave.open(str(p),'wb') as f:
            f.setparams((1,2,RATE,0,'NONE',''))
            f.writeframes(pcm.tobytes())
        model=Engine()
        inference=InferenceDirector(12,high_recall=True)
        inference.report.update(call_limit=cap,audio_limit=float(cap))
        rows,report=recover_selectively(model,p,[],'vi',12,{'beam_size':3},spans,
                                         adaptive_gaps=True,inference=inference)
        return dict(call_cap=cap, calls=model.calls, decoded_seconds=report['decoded_seconds'],
                    recovered_rows=[[r.start,r.end,r.text] for r in rows],
                    unresolved=len(report['unresolved']), exact_input_hits=report.get('exact_input_hits',0),
                    coverage_delta=report.get('coverage_delta'))


if __name__=='__main__':
    print(json.dumps(dict(version=__version__, scope='synthetic PCM, simulated ASR, real recovery scheduler',
                          repeated=benchmark(False,8), mixed_budget=benchmark(True,4)),ensure_ascii=False,indent=2))
