from vnvoice.recovery_decision import timing_review, review_margins
from vnvoice.video_tools import Cue
from test_rc121_coverage import row


def test_hint_expands_only_required_side():
    old=row(2,3,'你好')
    record=timing_review(old,'retry',[row(.1,2,'你好')],1)
    c=Cue(2000,3000,'你好')
    assert review_margins([c],[c],[record],{})=={0:(980,500)}


def test_caps_and_preserves_existing():
    c=Cue(2000,3000,'你好')
    r=timing_review(row(2,3,'你好'),'retry',[row(0,6,'你好')],0)
    assert review_margins([c],[c],[r],{0:(1000,600)})=={0:(1500,1200)}


def test_ambiguous_and_changed_text():
    c=Cue(2000,3000,'你好'); r=timing_review(row(2,3,'你好'),'retry',[row(0,6,'你好')],0)
    assert review_margins([c,c],[c,c],[r],{})=={}
    assert review_margins([c],[Cue(2000,3000,'其他')],[r],{})=={}


def test_bad_or_different_text_hint():
    c=Cue(2000,3000,'你好'); r=timing_review(row(2,3,'你好'),'retry',[row(0,6,'其他')],0)
    assert 'hint_start_ms' not in r
    assert review_margins([c],[c],[dict(r,hint_start_ms=True,hint_end_ms=6000)],{})=={}


def test_hints_use_current_boundary():
    c=Cue(2000,3000,'你好'); r=timing_review(row(2,3,'你好'),'retry',[row(1,3,'你好')],0)
    assert review_margins([c],[Cue(1500,3000,'你好')],[r],{})=={0:(580,500)}


def test_invalid_segment_without_words():
    r=timing_review(row(2,3,'你好'),'retry',[row(float('nan'),3,'你好')],0)
    assert 'hint_start_ms' not in r


def test_mock_alignment_can_reach_earlier_speech(tmp_path):
    import wave
    from vnvoice.ctc_alignment import refine_ctc
    p=tmp_path/'source.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','')); w.writeframes(bytes(16000*2*4))
    c=Cue(2000,3000,'你好',speaker='A')
    r=timing_review(row(2,3,'你好'),'retry',[row(1.1,3,'你好')],0)
    m=review_margins([c],[c],[r],{})
    calls=[]
    def align(pcm,text):
        calls.append(len(pcm))
        # Synthetic oracle requires that the requested window contains 1.1s.
        lo=3500-len(pcm)//16
        return (1100-lo,3000-lo) if lo<=1100 else None
    assert refine_ctc([c],p,align,selected={0})==[c]
    out=refine_ctc([c],p,align,selected={0},margins=m)
    assert out[0].start_ms==1100 and out[0].speaker=='A'
    assert calls==[32000,39680]
