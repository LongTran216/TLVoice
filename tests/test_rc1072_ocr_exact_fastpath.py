from vnvoice import subtitle_reconstruction as m
from vnvoice.video_tools import Cue


def test_exact_bypasses_fuzzy(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('redundant fuzzy comparison')
    monkeypatch.setattr(m, 'SequenceMatcher', forbidden)
    rows=[dict(start_ms=0,end_ms=1000,text='你好世界',confidence=.99,count=3,review=False)]
    speech=[Cue(0,1000,'你好世界')]
    out, report=m.reconstruct_visual(rows,speech)
    assert out==speech
    assert report['comparisons'][0]['similarity']==1.0


def test_compact_agreement_does_not_imply_exact():
    rows=[dict(start_ms=0,end_ms=1000,text='12 34',confidence=.99,count=3,review=False)]
    speech=[Cue(0,1000,'1234')]
    out, report=m.reconstruct_visual(rows,speech)
    assert out==speech
    assert not report['comparisons'][0]['exact']
    assert report['comparisons'][0]['needs_review']
    assert report['comparisons'][0]['similarity']==1.0
