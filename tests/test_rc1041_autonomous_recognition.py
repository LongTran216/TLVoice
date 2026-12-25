import threading
import wave
from types import SimpleNamespace as S

import numpy as np
import pytest

from vnvoice.pipeline_recovery import recover_selectively
from vnvoice.inference_director import InferenceDirector
from vnvoice.speech_first import RATE


def fixture(tmp_path, distinct=False):
    p = tmp_path / 'repeated.wav'
    clip = (3000 * np.sin(np.arange(RATE) * .1)).astype('<i2')
    data = np.zeros(12 * RATE, dtype='<i2')
    spans = [(i*RATE,(i+1)*RATE) for i in (1,3,5)]
    for n,(a,b) in enumerate(spans):
        data[a:b] = clip if not (distinct and n == 2) else -clip
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE',''))
        f.writeframes(data.tobytes())
    return p, spans


class Engine:
    def __init__(self, kind='good', cancel=None):
        self.calls=[]
        self.kind=kind
        self.cancel=cancel
    def transcribe(self, audio, **kw):
        self.calls.append(kw['beam_size'])
        if self.cancel: self.cancel.set()
        if self.kind == 'empty': return iter([]), None
        row=S(start=.05,end=.95,text='xin chào',avg_logprob=-1.5 if self.kind=='weak' else -.1,
              no_speech_prob=.1,compression_ratio=1.,words=[])
        return iter([row]),None


def run(m,p,spans,**kw):
    return recover_selectively(m,p,[], 'vi',12,{'beam_size':3},spans,adaptive_gaps=True,**kw)


def test_repeated_pcm_reuses_both_distinct_beams(tmp_path):
    p,spans=fixture(tmp_path); m=Engine()
    out,report=run(m,p,spans)
    assert m.calls == [3,4]
    assert len(out)==3
    assert [r.start for r in out]==pytest.approx([1.05,3.05,5.05])
    assert report['exact_input_hits']==4
    assert report['exact_input_saved_seconds']==4
    assert report['decode_calls']==2


def test_budget_saves_unique_region(tmp_path):
    p,spans=fixture(tmp_path,distinct=True); m=Engine()
    inf=InferenceDirector(12,high_recall=True)
    inf.report.update(call_limit=4,audio_limit=4.)
    out,r=run(m,p,spans,inference=inf)
    assert len(out)==3 and m.calls==[3,4,3,4]
    assert inf.report['calls']==4 and r['exact_input_hits']==2


@pytest.mark.parametrize('kind',['weak','empty'])
def test_no_cross_region_negative_reuse(tmp_path,kind):
    p,spans=fixture(tmp_path); m=Engine(kind)
    out,r=run(m,p,spans)
    assert not out and m.calls==[3,3,3]
    assert r['exact_input_hits']==0 and len(r['unresolved'])==3


def test_persist_location_checkpoint_and_resume(tmp_path):
    p,spans=fixture(tmp_path); cp=tmp_path/'cp'; m=Engine()
    out,r=run(m,p,spans,checkpoint=cp)
    assert len(list(cp.glob('*.json')))==6
    m2=Engine(); again,r2=run(m2,p,spans,checkpoint=cp)
    assert not m2.calls and r2['cache_hits']==6
    assert [(s.start,s.end,s.text) for s in again]==[(s.start,s.end,s.text) for s in out]


def test_coverage_delta_samples_and_scope(tmp_path):
    p,spans=fixture(tmp_path); out,r=run(Engine(),p,spans)
    delta=r['coverage_delta']
    assert delta['before_samples']==3*RATE
    assert delta['after_samples']==4800
    assert delta['net_covered_samples']==43200
    assert delta['before_regions']==3 and delta['after_regions']==6
    assert 'not verified' in delta['scope']


def test_cancel_after_model_returns_no_segments(tmp_path):
    p,spans=fixture(tmp_path); stop=threading.Event()
    cp=tmp_path/'cp'
    with pytest.raises(InterruptedError):
        run(Engine('empty',cancel=stop),p,spans[:1],cancel=stop,checkpoint=cp)
    assert not list(cp.glob('*.json'))


def test_cancel_at_final_progress(tmp_path):
    p,spans=fixture(tmp_path); stop=threading.Event()
    def progress(done,total,message):
        if done==total: stop.set()
    with pytest.raises(InterruptedError):
        run(Engine(),p,spans,cancel=stop,progress=progress)


def test_progress_cannot_change_decode_options(tmp_path):
    p,spans=fixture(tmp_path); m=Engine(); opts={'beam_size':3}; hints={'hotwords':'xin chào'}
    def progress(*args): opts['beam_size']=8; hints['hotwords']='other'
    recover_selectively(m,p,[],'vi',12,opts,spans,adaptive_gaps=True,progress=progress,hints=hints)
    assert m.calls==[3,4]


def test_diagnostics_keeps_numeric_coverage_without_transcript(tmp_path):
    from vnvoice.recognition_report import recognition_diagnostics
    p,spans=fixture(tmp_path); _,r=run(Engine(),p,spans)
    r['coverage_delta']['private']='not for display'
    d=recognition_diagnostics({'recall_audit':r})['recall_audit']
    assert d['exact_input_hits']==4 and d['exact_input_saved_seconds']==4
    assert d['coverage_delta']['after_samples']==4800
    assert 'private' not in str(d)
