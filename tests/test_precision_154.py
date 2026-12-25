from types import SimpleNamespace as S
import wave
from vnvoice.subtitle_ai import clean_transcription_segments
from vnvoice.precision_asr import reject_silent_segments

def seg(**kw):
    return S(**dict(dict(start=0,end=2,text='hello',words=[],avg_logprob=-.2,no_speech_prob=.1),**kw))

def test_bad_words_and_duration():
    s=seg(words=[S(start=float('nan'),end=1),S(start=.8,end=1.9),S(start=.2,end=.5),S(start=8,end=9)])
    c=clean_transcription_segments([s],1.5)[0]
    assert (c.start_ms,c.end_ms)==(0,1500)  # RC58: incomplete/out-of-order words are not trusted

def test_invalid():
    assert not clean_transcription_segments([seg(start=float('nan')),seg(start=3)],2)

def test_repetition_preserved():
    assert len(clean_transcription_segments([seg(end=1),seg(start=1,end=2)]))==2

def test_silence(tmp_path):
    p=tmp_path/'s.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','')); w.writeframes(bytes(64000))
    good=seg(); bad=seg(avg_logprob=-1.5,no_speech_prob=.95)
    assert reject_silent_segments([good,bad],p)==[good]
