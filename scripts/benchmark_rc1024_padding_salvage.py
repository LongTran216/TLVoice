"""Deterministic real PCM / fake ASR comparison; not an accuracy benchmark."""
import json
import tempfile
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from vnvoice import __version__
from vnvoice.deep_gap_recovery import recover_residual
from vnvoice.recovery_policy import DecodeBudget

class Decoder:
    def __init__(self): self.calls=[]
    def transcribe(self, samples, **kwargs):
        self.calls.append(len(samples))
        return iter([SimpleNamespace(start=.3,end=.7,text='test',words=[],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)]), SimpleNamespace(language='zh')

def main():
    rows=[]
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)/'source.wav'
        for mode in ('balanced','deep'):
            for blocked in (False,True):
                samples=np.zeros(64000,dtype='<i2')
                for a,b in [(1000,1400),(2500,2900)]: samples[a*16:b*16]=1000
                if blocked: samples[400*16:700*16]=1
                with wave.open(str(p),'wb') as f:
                    f.setparams((1,2,16000,0,'NONE','')); f.writeframes(samples.tobytes())
                m=Decoder()
                with wave.open(str(p),'rb') as f, patch('vnvoice.acoustic_intelligence.recovery_view',lambda x:(x,'raw_fallback')):
                    out=recover_residual(m,f,[(1000,1400),(2500,2900)],[],'zh',{'beam_size':3,'patience':1},mode=mode,budget=DecodeBudget(1,1.0))
                r=out.deep_report
                rows.append(dict(mode=mode,first_padding_nonzero=blocked,calls=len(m.calls),audio_seconds=r['audio_seconds'],coverage_gain_ms=r['coverage_gain_ms'],remaining_ms=r['remaining_ms'],deferred=r['deferred'],cues=[[c.start_ms,c.end_ms,c.text] for c in out],padding_evidence_reads=r.get('primary_padding_evidence_reads'),padding_evidence_hits=r.get('primary_padding_evidence_hits')))
    print(json.dumps(dict(version=__version__,fixture='synthetic PCM; fake decoder',cases=rows),indent=2))
if __name__=='__main__': main()
