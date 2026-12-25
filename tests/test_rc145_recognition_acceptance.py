import copy
import json
import wave
import pytest
from vnvoice.recognition_acceptance import evaluate_run, compare_runs, measure
from vnvoice.video_tools import Cue, write_srt


def test_measure():
    with measure() as t:
        assert t['samples']>=1
    assert t['elapsed_seconds']>=0 and t['parent_cpu_seconds']>=0 and t['sampled_peak_tree_rss_mib']>0


def test_benchmark_real_wav_mock_inference(tmp_path,monkeypatch):
    from vnvoice import model_manager, subtitle_ai
    source=tmp_path/'clip.wav'; ref=tmp_path/'reference.srt'; model=tmp_path/'model';model.mkdir()
    (model/'model.bin').write_bytes(b'fake model')
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,16000,'NONE','not compressed'));f.writeframes(b'\0'*32000)
    write_srt([Cue(100,800,'你好')],ref)
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a,**kw:dict(ready=True,path=str(model)))
    def fake(source,**kw):
        kw['coverage_out']['recognition_performance']={'whisper_calls':1}
        return [Cue(120,790,'你好')]
    monkeypatch.setattr(subtitle_ai,'transcribe_video',fake)
    r=evaluate_run(source,ref,tmp_path/'out',dict(language='zh'))
    assert r['status']=='completed' and r['metrics']['cer']==0 and r['metrics']['boundaries']['onset']['p95_absolute_ms']==20
    assert r['primary_weights']['model.bin'] and r['telemetry']['rtf']>=0
    assert json.loads((tmp_path/'out'/'report.json').read_text())==r
    assert compare_runs(r,r)['quality_gate']=='passed'
    bad=copy.deepcopy(r);bad['metrics']['cer']=.5
    assert compare_runs(r,bad)['quality_gate']=='failed'
    bad=copy.deepcopy(r);bad['primary_weights']={}
    with pytest.raises(ValueError,match='primary_weights'): compare_runs(r,bad)
    bad=copy.deepcopy(r);bad['metrics']['boundaries']['onset']=None
    assert compare_runs(r,bad)['quality_gate']=='inconclusive'
    with pytest.raises(FileExistsError): evaluate_run(source,ref,tmp_path/'out',{})
    def fail(*a,**kw): raise RuntimeError('test failure')
    monkeypatch.setattr(subtitle_ai,'transcribe_video',fail)
    with pytest.raises(RuntimeError): evaluate_run(source,ref,tmp_path/'failed',{})
    assert json.loads((tmp_path/'failed'/'report.json').read_text())['status']=='failed'


def test_persistent_exact_reuse(tmp_path):
    from test_rc121_coverage import row, Model
    from vnvoice.coverage_asr import audit_coverage
    source=tmp_path/'pcm.wav'
    with wave.open(str(source),'wb') as f:
        f.setparams((1,2,16000,48000,'NONE','not compressed')); f.writeframes(b'\x01\x00'*48000)
    old=row(0,3,'原文',score=-1.4)
    opts=dict(contextual=True,adaptive=True,checkpoint=tmp_path/'cache')
    a=Model(['新文','新文']); b=Model([])
    x,r=audit_coverage(a,source,source,[old],'zh',3,{'beam_size':6},**opts)
    y,s=audit_coverage(b,source,source,[old],'zh',3,{'beam_size':6},**opts)
    assert a.calls==2 and b.calls==0 and x==y
    assert r['memory_hits']==s['memory_hits']==1 and s['cache_hits']==2
    assert r['uncertain_existing']==s['uncertain_existing']
