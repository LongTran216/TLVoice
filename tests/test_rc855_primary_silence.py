import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.precision_asr import reject_silent_segments

@pytest.mark.parametrize('sample', [1,-1,32,-32])
def test_weak_signal_preserved(tmp_path,sample):
    p=tmp_path/'a.wav'
    data=bytearray(32000); data[16000:16002]=sample.to_bytes(2,'little',signed=True)
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data)
    row=S(start=.2,end=.8,no_speech_prob=.95,avg_logprob=-1.5)
    assert reject_silent_segments([row],p)==[row]

@pytest.mark.parametrize('case',['truncated','outside','invalid_score','zero'])
def test_evidence_required(tmp_path,case):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(32000))
    row=S(start=.2,end=.8,no_speech_prob=.95,avg_logprob=-1.5)
    if case=='truncated': p.write_bytes(p.read_bytes()[:10000])
    if case=='outside': row.end=1.1
    if case=='invalid_score': row.avg_logprob=float('nan')
    assert reject_silent_segments([row],p)==([] if case=='zero' else [row])
