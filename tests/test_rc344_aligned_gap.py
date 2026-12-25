import wave
from types import SimpleNamespace as S
import pytest
from vnvoice.gap_batch_asr import recognize_packed, split_aligned_words
from test_rc339_gap_packing import pcm, segment


def words():
    return [S(start=.1,end=.4,word='你好',probability=.95), S(start=1.2,end=1.4,word=' 再见',probability=.9)]


def test_complete_alignment_recovers_two_regions_without_retry(tmp_path):
    class Model:
        calls=0
        def transcribe(self,x,**kw):
            self.calls+=1
            row=segment(.1,1.4,'你好 再见'); row.words=words()
            return iter([row]),S(language='zh')
    m=Model()
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        cues=recognize_packed(m,f,[(1000,1500),(3000,3500)],'zh',dict(beam_size=5,patience=1),folder=tmp_path/'cache')
        assert [(c.start_ms,c.end_ms,c.text) for c in cues]==[(1100,1400,'你好'),(3100,3300,'再见')]
        again=recognize_packed(m,f,[(3000,3500)],'zh',dict(beam_size=5,patience=1),folder=tmp_path/'cache')
        assert [(c.start_ms,c.end_ms,c.text) for c in again]==[(3100,3300,'再见')]
    assert m.calls==1

@pytest.mark.parametrize('failure',['weak','cross','silence','missing','overlap','nan'])
def test_unsafe_alignment_rejected(failure):
    row=segment(.1,1.4,'你好 再见'); row.words=words()
    if failure=='weak': row.words[1].probability=.59
    if failure=='cross': row.words[0].end=.6
    if failure=='silence': row.words[0].start=.6; row.words[0].end=.8
    if failure=='missing': row.text+='啊'
    if failure=='overlap': row.words[1].start=.3
    if failure=='nan': row.words[1].probability=float('nan')
    assert not split_aligned_words(row,[(0,500,1000,1500),(1100,1600,3000,3500)])


def test_cancel_during_lazy_results(tmp_path):
    from threading import Event
    cancel=Event(); consumed=[]
    class Model:
        def transcribe(self,x,**kw):
            def rows():
                cancel.set()
                yield segment(.1,.4)
                consumed.append(True)
                yield segment(1.2,1.4)
            return rows(),S(language='zh')
    with wave.open(str(pcm(tmp_path/'x.wav',10)),'rb') as f:
        with pytest.raises(InterruptedError):
            recognize_packed(Model(),f,[(1000,1500),(3000,3500)],'zh',dict(beam_size=5,patience=1),cancel=cancel)
    assert not consumed
