import wave
from types import SimpleNamespace as S
import threading
import pytest
from vnvoice.speech_first import uncovered
from vnvoice.asr_recovery import recover_gaps
from vnvoice.recognition_performance import EvidenceCache


def test_uncovered_merges_overlapping_unsorted_evidence():
    assert uncovered([(32000,64000),(0,48000),(0,48000)], [S(start=1,end=2,text='a')]) == [(0,16000),(32000,64000)]


def test_uncovered_ignores_invalid_times():
    assert uncovered([(0,32000)], [S(start=None,end=1,text='x'), S(start=float('nan'),end=1,text='y')]) == [(0,32000)]


def pcm(tmp_path):
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x00\x01'*160000)
    return p


def test_duplicate_gates_only_decode_once_pair(tmp_path):
    class Model:
        calls=0
        def transcribe(self,a,**kw):
            self.calls+=1
            return iter([S(start=.1,end=.8,text='你好',avg_logprob=-.2,no_speech_prob=.1,compression_ratio=1.,words=[])]),None
    m=Model()
    out=recover_gaps(m,pcm(tmp_path),[], 'zh',10,{'beam_size':4},gate=lambda a:[(16000,32000)]*5,fraction=1)
    assert m.calls==2 and len(out)==1


def test_cancel_on_empty_model_result(tmp_path):
    stop=threading.Event()
    class Model:
        def transcribe(self,a,**kw):
            stop.set(); return iter([]),None
    with pytest.raises(InterruptedError):
        recover_gaps(Model(),pcm(tmp_path),[],'zh',10,{'beam_size':4},gate=lambda a:[(16000,32000)],cancel=stop)


def test_corrupt_regional_cache_recovers(tmp_path,monkeypatch):
    from vnvoice import resource_runtime as r
    monkeypatch.setattr(r,'memory_snapshot',lambda:None)
    cache=EvidenceCache(tmp_path,'independent',{})
    assert cache.run(['key'],lambda:'old')=='old'
    p=next(tmp_path.glob('evidence-*.json'))
    p.write_text('['*2000+'0'+']'*2000)
    assert cache.run(['key'],lambda:'new')=='new'
    assert EvidenceCache(tmp_path,'independent',{}).run(['key'],lambda:'unexpected')=='new'
