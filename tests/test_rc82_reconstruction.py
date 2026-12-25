from types import SimpleNamespace as S
from vnvoice.precision_asr import split_word_segments
from vnvoice.subtitle_reconstruction import reconstruct_visual
from vnvoice.video_tools import Cue
import pytest


def test_fragment_guard_inside_segment():
    words=[S(start=0,end=.3,word='我'),S(start=.8,end=2,word='男朋友'),S(start=2,end=3,word='就在外面')]
    seg=S(start=0,end=3,text='我男朋友就在外面',words=words)
    assert len(list(split_word_segments([seg])))==2
    out=list(split_word_segments([seg],protect_fragments=True))
    assert [(x.start,x.end,x.text) for x in out]==[(0,3,seg.text)]


def test_guard_preserves_sentence_and_pause():
    for words in ([S(start=0,end=.3,word='啊！'),S(start=.9,end=2,word='快走')], [S(start=0,end=.3,word='我'),S(start=2,end=3,word='快走')]):
        seg=S(start=0,end=3,text=''.join(w.word for w in words),words=words)
        assert len(list(split_word_segments([seg],protect_fragments=True)))==2


def visual(**kw):
    return dict(dict(start_ms=0,end_ms=1500,text='我男朋友就在外面',confidence=.96,count=5,review=False),**kw)


def speech(): return [Cue(0,300,'我'),Cue(300,800,'男朋友'),Cue(800,1500,'就在外面')]


def test_exact_reconstruction():
    original=speech(); out,report=reconstruct_visual([visual()],original)
    assert len(out)==1 and out[0].text.replace(' ','')=='我男朋友就在外面'
    assert (out[0].start_ms,out[0].end_ms)==(0,1500)
    assert len(report['speech_original'])==3 and len(report['merges'])==1


@pytest.mark.parametrize('row',[visual(text='我男朋友就在里面'),visual(review=True),visual(count=1),visual(confidence=.8),visual(start_ms=290),visual(end_ms=3000)])
def test_different_or_weak_visual_preserves_speech(row):
    original=speech(); out,report=reconstruct_visual([row],original)
    assert out==original and not report['merges']


def test_ambiguous_and_speaker():
    original=speech(); assert reconstruct_visual([visual(),visual()],original)[0]==original
    original[1].speaker='B'; assert reconstruct_visual([visual()],original)[0]==original


def test_missing_visual_only():
    out,report=reconstruct_visual([visual(start_ms=2000,end_ms=3000)],speech())
    assert out==speech() and report['comparisons'][0]['speech_indices']==[] and report['comparisons'][0]['needs_review']


def test_cancel():
    import threading
    e=threading.Event();e.set()
    with pytest.raises(InterruptedError): reconstruct_visual([visual()],speech(),e)


def test_hybrid_integration(tmp_path,monkeypatch):
    from vnvoice import video_ocr,subtitle_ai
    source=tmp_path/'a.mp4';source.write_bytes(b'x')
    monkeypatch.setattr(video_ocr,'extract_video_ocr',lambda *a,**k:{'rows':[visual()]})
    monkeypatch.setattr(subtitle_ai,'transcribe_video',lambda *a,**k:speech())
    report=tmp_path/'report.json'
    result=video_ocr.recognize_visual(source,hybrid=True,fusion_preference='reconstruct',fusion_report=report)
    assert len(result['cues'])==1 and report.is_file()


def test_manual_correction_requires_selection():
    from vnvoice.subtitle_reconstruction import apply_visual_choices
    original=[Cue(0,1500,'聚载可是不对的')]
    out,report=reconstruct_visual([visual(text='拒载可是不对的')],original)
    assert out==original and len(report['manual_candidates'])==1
    assert apply_visual_choices(out,report,[])[0]==original
    fixed,audit=apply_visual_choices(out,report,[0])
    assert fixed[0].text=='拒载可是不对的' and fixed[0].end_ms==1500 and len(audit['manual_applied'])==1


def test_real_sample_missing_text_not_invented():
    # Excerpt from supplied ASS at 45–49 seconds; visual evidence is a transcription of a sampled frame.
    original=[Cue(45260,46240,'你不要过来 我男'),Cue(47150,47350,'朋友'),Cue(47350,48910,'来吧 一下就结束了')]
    out,report=reconstruct_visual([visual(start_ms=46300,end_ms=47350,text='我男朋友就在外面')],original)
    assert out==original and report['comparisons'][0]['needs_review'] and not report['manual_candidates']
