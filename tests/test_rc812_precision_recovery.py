from test_rc121_coverage import pcm, row, Model
from vnvoice.coverage_asr import audit_coverage
import pytest

@pytest.mark.parametrize('texts,expected', [(['你快走','你慢走'], (0,2,0,2,0)), (['你走','你走'], (0,0,2,0,0)), (['你快走','你快走'], (1,0,0,0,2)), (['他快走','他快走'], (1,0,0,2,0))])
def test_completeness_admission(pcm,texts,expected):
    old=[row(0,3,'你走'),row(0,3,'你走')]
    out,r=audit_coverage(Model(texts),pcm,pcm,old,'zh',3,{'beam_size':6},contextual=True)
    assert out==old
    assert r['completeness_diff_reused']==expected[0]
    assert (r['completeness_diff_calls'],r['completeness_conflict_skips'],r['completeness_equal_skips'],r['completeness_unverified'],len(r['possible_omissions']))==expected

@pytest.mark.parametrize('empty',[True,False])
def test_cancel_at_generator_exhaustion(pcm,tmp_path,empty):
    from threading import Event
    stop=Event()
    class Engine:
        def transcribe(self,*a,**kw):
            def gen():
                if not empty: yield row(.1,.4)
                stop.set()
            return gen(),None
    folder=tmp_path/'checkpoint'
    with pytest.raises(InterruptedError):
        audit_coverage(Engine(),pcm,pcm,[],'zh',3,{'beam_size':6},cancel=stop,checkpoint=folder)
    assert not list(folder.glob('*.json'))
