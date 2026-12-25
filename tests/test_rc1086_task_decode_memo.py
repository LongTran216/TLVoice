import threading
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.task_decode_memo import TaskDecodeMemo

OPTS=dict(language='zh',temperature=0.,condition_on_previous_text=False,vad_filter=False,word_timestamps=True,beam_size=3,patience=1.)
class Model:
    def __init__(self,rows=None):self.calls=0;self.rows=rows
    def transcribe(self,audio,**kw):
        self.calls+=1
        rows=self.rows if self.rows is not None else [S(start=.1,end=.5,text='你好',avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.,words=[S(start=.1,end=.5,word='你好',probability=.9)])]
        return iter(rows),S(language=kw.get('language'))

def test_exact_bytes_and_policy_replay_with_isolation():
    m=Model();memo=TaskDecodeMemo(m);a=np.ones(16000,dtype=np.float32)*.01
    row=list(memo.transcribe(a,**OPTS)[0])[0]
    row.words[0].word='changed'
    cache=list(memo.transcribe(a.copy(),**OPTS)[0])[0]
    assert cache.words[0].word=='你好' and m.calls==1
    assert memo._vnvoice_last_cache_hit
    a[3]=.02
    list(memo.transcribe(a,**OPTS)[0])
    list(memo.transcribe(a,**(OPTS|{'beam_size':5}))[0])
    assert m.calls==3 and memo.report()['exact_replays']==1
    assert memo.report()['actual_audio_seconds']==3

def test_auto_conflict_and_invalid_rows_never_replayed():
    a=np.ones(16000,dtype=np.float32)
    m=Model();memo=TaskDecodeMemo(m)
    for opts in (OPTS|{'language':None},OPTS|{'beam_size':1}):
        for _ in range(2):list(memo.transcribe(a,**opts)[0])
    assert m.calls==4
    m=Model([S(start=.1,end=.5,text='x',words=[S(start=.1,end=.5,word='y',probability=.9)],avg_logprob=-.1,no_speech_prob=.1,compression_ratio=1.)])
    memo=TaskDecodeMemo(m)
    for _ in range(2):list(memo.transcribe(a,**OPTS)[0])
    assert m.calls==2 and not memo.report()['exact_replays']

def test_empty_completed_is_task_local_and_bounded():
    a=np.ones(16000,dtype=np.float32)
    m=Model([]);memo=TaskDecodeMemo(m,max_entries=1,max_bytes=1024)
    for x in (a,a,a*2,a): assert list(memo.transcribe(x,**OPTS)[0])==[]
    assert m.calls==3 and memo.report()['exact_replays']==1
    assert memo.report()['entries']==1
    assert list(TaskDecodeMemo(m).transcribe(a,**OPTS)[0])==[]
    assert m.calls==4

def test_interruption_does_not_publish_partial_evidence():
    stop=threading.Event()
    class Broken:
        def transcribe(self,*a,**kw):
            def gen():
                stop.set()
                yield S()
            return gen(),S(language='zh')
    memo=TaskDecodeMemo(Broken(),stop)
    with pytest.raises(InterruptedError):memo.transcribe(np.ones(16000,dtype=np.float32),**OPTS)
    assert memo.report()['entries']==0
