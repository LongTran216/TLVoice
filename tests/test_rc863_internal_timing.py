from types import SimpleNamespace as S
from test_rc859_recovery_overlap import pcm, row, Model
from vnvoice.asr_recovery import recover_gaps, _timing_agreement

def cue(a,b,text):
    return S(**(vars(row(a,b))|{'text':text}))

def test_internal_boundary_conflict(pcm):
    m=Model(lambda n: [])
    def transcribe(a,**kw):
        m.calls+=1
        split=1 if m.calls==1 else 2
        return iter([cue(0,split,'Xin chào'),cue(split,3,'Bạn ơi')]),None
    m.transcribe=transcribe
    assert recover_gaps(m,pcm,[],'vi',10,{'beam_size':4},speech_spans=[(0,48000)],fraction=1)==[]
    assert m.calls==2

def test_small_difference():
    assert _timing_agreement([cue(0,1,'Xin chào'),cue(1,3,'Bạn ơi')],[cue(0,1.2,'Xin chào'),cue(1.2,3,'Bạn ơi')])

def test_different_segmentation():
    assert _timing_agreement([cue(0,3,'Xin chào bạn ơi')],[cue(0,1,'Xin chào'),cue(1,3,'bạn ơi')])

def test_internal_word_conflict():
    def r(split):
        return S(start=0,end=3,text='Xin chào',words=[S(start=0,end=split,word='Xin'),S(start=split,end=3,word=' chào')])
    assert not _timing_agreement([r(1)],[r(2)])
