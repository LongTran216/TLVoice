import sys
import wave
import threading
from types import SimpleNamespace as S
import numpy as np
import pytest
from vnvoice.pipeline_recovery import recover_selectively
from test_rc121_coverage import row, Model
from vnvoice.coverage_asr import audit_coverage


def make_pcm(tmp_path, duration=10):
    p=tmp_path/'pcm.wav'
    data=(3000*np.sin(np.arange(duration*16000)*.1)).astype('<i2')
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data.tobytes())
    return p


def run(model,p,rows,spans,duration=10,**kwargs):
    return recover_selectively(model,p,rows,'zh',duration,{'beam_size':3},spans,**kwargs)


def test_no_vad_no_extra_inference(tmp_path):
    p=make_pcm(tmp_path); old=[row(1,2),row(3,4)]
    m=Model([])
    out,r=run(m,p,old,[(16000,32000),(48000,64000)])
    assert out==old and m.calls==0 and len(r['skipped_no_vad'])==3


def test_empty_supported_gap_stops_after_one(tmp_path):
    p=make_pcm(tmp_path); m=Model([''])
    out,r=run(m,p,[],[(16000,32000)])
    assert out==[] and m.calls==1 and r['early_exit']==1
    assert r['unresolved'][0]['reason']=='vad_supported_whisper_empty'


def test_two_pass_gap_and_cached_resume(tmp_path):
    p=make_pcm(tmp_path); m=Model(['好','好']); cp=tmp_path/'cp'
    out,r=run(m,p,[],[(16000,32000)],checkpoint=cp)
    assert m.calls==2 and out[0].text=='好' and out[0].start==1.1 and r['recovered']==1
    m=Model([]); again,r=run(m,p,[],[(16000,32000)],checkpoint=cp)
    assert m.calls==0 and r['cache_hits']==2 and again[0].text==out[0].text


def test_suspicious_row_single_retry_preserve_on_empty(tmp_path):
    p=make_pcm(tmp_path); old=row(1,2,'原文',-1.4); m=Model([''])
    out,r=run(m,p,[old],[(16000,32000)])
    assert out==[old] and m.calls==1 and len(r['uncertain_existing'])==1


def test_actual_budget_3_minute(tmp_path):
    p=make_pcm(tmp_path,180); spans=[(i*16000,(i+1)*16000) for i in range(0,180,3)]
    m=Model(['']*12); out,r=run(m,p,[],spans,180)
    assert m.calls==12 and r['call_limit']==12 and r['deferred']==60
    assert len(r['unresolved'])==60 and sum(v['reason']=='inference_budget' for v in r['unresolved'])==48


def test_second_pass_budget_preserves_unconfirmed_candidate(tmp_path):
    p=make_pcm(tmp_path); m=Model(['好','好','好','好']); pending=[]
    out,r=run(m,p,[],[(16000,32000),(48000,64000),(80000,96000)],pending=pending)
    assert m.calls==4 and len(out)==2 and len(r['unresolved'])==1


def test_cancel(tmp_path):
    p=make_pcm(tmp_path); stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): run(Model([]),p,[],[],cancel=stop)


def test_compare_legacy_empty_non_speech(tmp_path):
    p=make_pcm(tmp_path,30); old=[row(i+.1,i+.8,'好') for i in range(0,30,2)]
    spans=[(round(s.start*16000),round(s.end*16000)) for s in old]
    m=Model(['']*200); legacy,_=audit_coverage(m,p,p,old,'zh',30,{'beam_size':3},bandpass=p,selective=True,adaptive=True)
    calls=m.calls; m=Model([]); new,r=run(m,p,old,spans,30)
    assert new==legacy and calls>0 and m.calls==0
    print(f'RC148 coverage {calls} mock calls; RC149 {m.calls} mock calls; identical rows')


def test_actual_entrypoint_lean_route(tmp_path,monkeypatch):
    from vnvoice import subtitle_ai, model_manager, decoded_audio_cache, speech_first, speech_preprocessing, adaptive_asr, coverage_asr
    source=tmp_path/'src.mp4'; source.write_bytes(b'fake'); p=make_pcm(tmp_path)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(tmp_path)})
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda source,target,**kwargs: target.write_bytes(p.read_bytes()) and {})
    monkeypatch.setattr(speech_first,'scan',lambda *a,**kw: ([(16000,32000)],160000))
    def forbidden(*a,**k): raise AssertionError('legacy path must not run')
    monkeypatch.setattr(speech_preprocessing,'enhance_asr_pcm',forbidden)
    monkeypatch.setattr(adaptive_asr,'retry_segments',forbidden)
    monkeypatch.setattr(coverage_asr,'audit_coverage',forbidden)
    from vnvoice import pipeline_recovery
    original_recover = pipeline_recovery.recover_selectively
    def checked_recover(*args, **kwargs):
        assert kwargs['internal_audit'] is True
        return original_recover(*args, **kwargs)
    monkeypatch.setattr(pipeline_recovery, 'recover_selectively', checked_recover)
    calls=[]
    class Engine:
        def __init__(self,*a,**k): pass
        def transcribe(self,*a,**k):
            calls.append(k['beam_size']);return iter([row(.25,1.25,'你好')]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Engine))
    coverage={}; result=subtitle_ai.transcribe_video(str(source),language='zh',recognition_mode='adaptive',audio_enhancement='recall_auto',alignment_mode='fast',coverage_out=coverage)
    assert result and len(calls)==1
    assert set(coverage['recognition_performance']['stage_seconds'])=={'prepare','speech_map','primary','recovery','postprocess_alignment'}
    assert coverage['recall_audit']['decode_calls']==0
    assert coverage['recall_audit']['policy']=='rc149-single-recovery-queue'


def test_wall_budget_stops_new_inference(tmp_path,monkeypatch):
    from vnvoice import pipeline_recovery as mod
    times=iter([0.,20.]); monkeypatch.setattr(mod,'perf_counter',lambda: next(times))
    p=make_pcm(tmp_path); m=Model([''])
    _,r=run(m,p,[],[(16000,32000),(48000,64000)])
    assert m.calls==1 and r['whisper_inference_seconds']==20.
    assert r['unresolved'][-1]['reason']=='inference_budget'


def test_audio_budget_stops_second_view(tmp_path):
    p=make_pcm(tmp_path); m=Model(['好'])
    out,r=run(m,p,[],[(16000,64000)])
    assert m.calls==1 and not out and r['decoded_seconds']==3.
    assert r['unresolved'][0]['reason']=='inference_budget'
