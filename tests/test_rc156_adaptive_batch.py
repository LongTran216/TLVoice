from types import SimpleNamespace as NS
from threading import Event
import pytest
from vnvoice.adaptive_batch import choose_batch, primary_batch
from vnvoice.recognition_director import build_plan
from vnvoice.recognition_workspace import hybrid_policy


def ram(gib): return {'available': int(gib*2**30)}

@pytest.mark.parametrize('model,duration,threads,free,expected', [
    ('small',120,4,9,4),('small',120,2,5,2),('medium',120,8,7,2),
    ('medium',120,8,5,0),('small',10,8,12,0),('small',301,8,12,0),
    ('small',120,1,12,0),('small',120,4,0,0)])
def test_policy(model,duration,threads,free,expected):
    assert choose_batch(model,duration,threads,ram(free)) == expected
    assert choose_batch(model,duration,threads,None) == 0


def row(start=0,end=1,score=-.1,words=True):
    return NS(start=start,end=end,text='hello',avg_logprob=score,compression_ratio=1.,no_speech_prob=.01,
              words=[NS(start=start,end=end,word='hello',probability=.99)] if words else [])


def run(rows, *, cancel=None, snapshot=None, fail=False):
    telemetry={'whisper_calls':0,'whisper_inference_seconds':0.}; observed={}
    class Pipeline:
        def __init__(self,model): observed['engine']=model
        def transcribe(self,audio,**kw):
            observed.update(kw)
            def generate():
                yield from rows
                if fail: raise RuntimeError('inference failed')
            return generate(),NS(language='en')
    result=primary_batch('engine','audio',dict(language='en',vad_filter=True,word_timestamps=True,hotwords='hello',condition_on_previous_text=False,hallucination_silence_threshold=2.),model='small',duration=120,threads=4,cancel=cancel,progress=None,telemetry=telemetry,pipeline_factory=Pipeline,snapshot_fn=snapshot or (lambda:ram(9)))
    return result,telemetry,observed


def test_batch_preserves_parameters():
    result,t,opts=run([row(),row(2,3)])
    assert len(result[0])==2 and t['batch_primary']['status']=='accepted'
    assert opts['batch_size']==4 and opts['hotwords']=='hello' and opts['word_timestamps']
    assert t['whisper_calls']==1 and t['whisper_inference_seconds']>=0

@pytest.mark.parametrize('rows,reason', [([], 'quality_heuristic'),([row(score=-2)],'quality_heuristic'),([row(words=False)],'missing_word_timing'),([row(),row(.2,2)],'invalid_interval'),([row(end=121)],'invalid_interval')])
def test_invalid_batch_not_published(rows,reason):
    result,t,_=run(rows)
    assert result is None and t['batch_primary']['reason']==reason


def test_lazy_exception_discards_partial():
    result,t,_=run([row()],fail=True)
    assert result is None and t['batch_primary']['reason']=='RuntimeError'


def test_pressure_and_cancellation():
    snapshots=iter([ram(9),ram(.5)])
    result,t,_=run([row()],snapshot=lambda:next(snapshots))
    assert result is None and t['batch_primary']['reason']=='memory_pressure'
    cancel=Event();cancel.set()
    with pytest.raises(InterruptedError): run([row()],cancel=cancel)


def test_routing_preserves_recall_and_model():
    direct=build_plan('batch','medium',5,False)
    assert not direct['speech_first'] and direct['selective']
    recall=build_plan('batch','medium',5,True)
    assert recall['speech_first'] and recall['audit'] and recall['selective']
    assert hybrid_policy('batch')==hybrid_policy('adaptive')


def test_explicit_batch_comparison():
    from vnvoice.recognition_acceptance import compare_runs
    from copy import deepcopy
    def report(mode):
        return dict(status='completed',version='test',identity={'id':1},config={'method':'asr','options':{'recognition_mode':mode,'model_size':'medium'}},environment={},cache_policy='cold',primary_weights=None,metrics=dict(cer=0,coverage=dict(missed_ms=0,extra_ms=0),boundaries=dict(matched=1,onset={'p95_absolute_ms':10},offset={'p95_absolute_ms':10})),telemetry=dict(elapsed_seconds=10,rtf=1))
    a,b=report('adaptive'),report('batch')
    with pytest.raises(ValueError): compare_runs(a,b)
    assert compare_runs(a,b,compare_batch=True)['quality_gate']=='inconclusive'
    b['evidence']={'recognition_performance':{'batch_primary':{'status':'accepted'}}}
    assert compare_runs(a,b,compare_batch=True)['quality_gate']=='passed'
    c=deepcopy(b);c['config']['options']['model_size']='small'
    with pytest.raises(ValueError): compare_runs(a,c,compare_batch=True)


@pytest.mark.parametrize('bad',[False,True])
def test_entrypoint_batch_and_fallback(tmp_path, monkeypatch, bad):
    import sys,wave
    from vnvoice import subtitle_ai, model_manager, asr_runtime, production_runtime, resource_runtime, adaptive_asr
    source=tmp_path/'source.mp4';source.write_bytes(b'fake')
    model=tmp_path/'model';model.mkdir();(model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(model)})
    monkeypatch.setattr(production_runtime,'release_tts',lambda:None)
    monkeypatch.setattr(resource_runtime,'memory_snapshot',lambda:ram(9))
    monkeypatch.setattr(resource_runtime,'cpu_budget',lambda *a,**k:4)
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000*60))
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*a,**k:rows)
    calls=[]
    class Model:
        def __init__(self,*a,**kw):calls.append('load')
        def transcribe(self,*a,**kw):calls.append('sequential');return iter([row()]),NS(language='en')
    class Pipeline:
        def __init__(self,model):pass
        def transcribe(self,*a,**kw):calls.append('batch');return iter([row(words=not bad)]),NS(language='en')
    monkeypatch.setitem(sys.modules,'faster_whisper',NS(WhisperModel=Model,BatchedInferencePipeline=Pipeline))
    evidence={};progress=[]
    result=subtitle_ai.transcribe_video(str(source),language='en',recognition_mode='batch',gap_recovery=False,alignment_mode='fast',coverage_out=evidence,progress=lambda d,t,s:progress.append(d/t))
    assert result and calls==(['load','batch','sequential'] if bad else ['load','batch'])
    assert evidence['recognition_performance']['batch_primary']['status']==('fallback' if bad else 'accepted')
    assert all(a<=b for a,b in zip(progress,progress[1:]))


def test_small_foreground_group_skips_mask(monkeypatch):
    import numpy as np
    from vnvoice import foreground_visual as fg
    from vnvoice.video_ocr import ExactFrameCache
    monkeypatch.setattr(fg,'foreground_key',lambda im:pytest.fail('unnecessary mask'))
    reader=lambda im:('hello',.99)
    cache=ExactFrameCache(reader)
    group=[(0,np.zeros((12,20),dtype=np.uint8)),(1,np.ones((12,20),dtype=np.uint8))]
    assert fg.read_foreground_group(group,reader,cache)==[(0,'hello',.99,False),(1,'hello',.99,False)]
