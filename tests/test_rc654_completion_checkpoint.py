from vnvoice.completion_checkpoint import *
from vnvoice.acoustic_acceptance import timing_evidence
from vnvoice.video_tools import Cue
from vnvoice.subtitle_evidence_store import EPOCH


def test_timing_roundtrip(tmp_path):
    key=digest('a'); data=timing_evidence(key,[],{'unchanged':2},0.3)
    assert save_timing(tmp_path,key,data)
    assert restore_timing(tmp_path,key)==data
    assert restore_timing(tmp_path,digest('b'),data) is None
    assert not save_timing(tmp_path,key,dict(data,elapsed=float('nan')))


def test_reviewed_resume(tmp_path):
    key=digest('a'); run=CompletionRun(); spans=[(0,100000)]
    first,_=run.plan(spans,[],100000)
    from types import SimpleNamespace
    run.record_result(SimpleNamespace(recovery_attempt_complete=True))
    assert save_reviewed_batch(tmp_path,key,run)
    restored=restore_run(tmp_path,key,100000)
    assert restored.batches==1 and restored.attempted==run.attempted
    second,_=restored.plan(spans,[Cue(0,1000,'ok')],100000)
    assert all(b<=x or y<=a for a,b in first for x,y in second)
    assert restored.batches==2
    assert restore_run(tmp_path,digest('different'),100000) is None


def test_recovery_scope(tmp_path):
    scope=('source',('sig',),('small','vi',5,True),'','dialogue','model',123,EPOCH)
    cues=[Cue(0,1000,'a')]
    key=recovery_key(tmp_path,scope,cues,[(0,2000)],2000,'none')
    assert key and key!=recovery_key(tmp_path,scope,cues,[(0,2000)],2000,'other')
    assert recovery_key(tmp_path,scope,cues,None,2000,'none') is None
    assert recovery_key(tmp_path,scope[:5]+(None,)+scope[6:],cues,[(0,2000)],2000,'none') is None


def test_corruption(tmp_path):
    key=digest('a'); data=timing_evidence(key,[],{},0)
    assert save_timing(tmp_path,key,data)
    next(tmp_path.rglob('*.json')).write_text('{broken')
    assert restore_timing(tmp_path,key) is None
