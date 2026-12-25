import wave, struct
from types import SimpleNamespace as S
from vnvoice.precision_asr import word_bounds, pcm_peak, pcm_rms
from vnvoice.subtitle_ai import refine_cues_with_audio
from vnvoice.video_tools import Cue

def test_partial_words():
    s=S(start=0,end=2,text='xin chào',words=[S(start=.5,end=1,word='chào')])
    assert word_bounds(s)==(0,2)

def test_pcm():
    b=struct.pack('<hh',-32768,32767)
    assert pcm_peak(b)==32768 and pcm_rms(b)>32760

def test_quiet_syllable_and_metadata(tmp_path):
    p=tmp_path/'a.wav'
    def write(quiet):
        with wave.open(str(p),'wb') as w:
            w.setparams((1,2,16000,0,'NONE',''))
            w.writeframes(b''.join(struct.pack('<h', (3000 if i%2 else -3000) if i>=8000 else quiet if i>=4000 else 0) for i in range(24000)))
    c=Cue(250,1100,'xin chào',speaker='A')
    write(100)
    assert refine_cues_with_audio([c],p)[0]==c
    write(0)
    out=refine_cues_with_audio([c],p)[0]
    assert 460<=out.start_ms<=520 and out.speaker=='A'
