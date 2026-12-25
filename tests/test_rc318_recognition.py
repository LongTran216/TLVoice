from types import SimpleNamespace as S
from vnvoice.asr_recovery import gaps
from vnvoice.ocr_timing import refine_rows
from vnvoice.speaker_quality import assess_cues


def test_invalid_intervals_filtered_before_sort():
    rows=[S(start=4.,end=5.),S(start=float('nan'),end=2.),S(start=1.,end=2.),S(start=None,end=3.)]
    assert list(gaps(rows,6.,.1))==[(0.,1.),(2.,4.),(5.,6.)]


def test_single_speaker_overlap_is_not_conflict():
    turns=[S(start_ms=0,end_ms=800,speaker='A'),S(start_ms=200,end_ms=1000,speaker='A')]
    a=assess_cues([S(start_ms=0,end_ms=1000)],turns)[0]
    assert a.speaker=='A' and a.score==1 and not a.overlap
    turns.append(S(start_ms=300,end_ms=500,speaker='B'))
    assert assess_cues([S(start_ms=0,end_ms=1000)],turns)[0].overlap


def test_recursive_ocr_checkpoint_recomputed(tmp_path):
    p=tmp_path/'cp.json'; p.write_text('['*2000+']'*2000)
    rows=[dict(start_ms=500,end_ms=1500,text='abc')]
    output,stats=refine_rows(rows,2,4,lambda *args: [],checkpoint=p)
    assert output==rows and stats['unresolved']==2 and stats['resumed']==0
