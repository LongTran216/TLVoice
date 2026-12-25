"""Cross-route lexical agreement and checkpoint migration regressions."""
import wave
from types import SimpleNamespace as S
from hashlib import sha256
import pytest
from vnvoice.asr_recovery import _timing_agreement, recover_gaps, verify_recovered
from vnvoice.adaptive_asr import retry_segments
from vnvoice.recovery_decision import compare_existing, matching_cues, review_margins
from vnvoice.pipeline_recovery import recover_selectively
from vnvoice.coverage_asr import audit_coverage
from vnvoice.recall_verifier import confirm_pending
from vnvoice.asr_consensus import decide
from vnvoice.video_tools import Cue


def row(a,b,text,score=-.2):
    return S(start=a,end=b,text=text,avg_logprob=score,no_speech_prob=.05,compression_ratio=1.,words=[])


def pcm(tmp_path, seconds=10):
    p=tmp_path/'audio.wav'
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(b'\x00\x10'*16000*seconds)
    return p


class Model:
    def __init__(self, replies): self.replies=iter(replies); self.calls=0
    def transcribe(self,*args,**kwargs):
        self.calls+=1
        return iter(next(self.replies)),None


class Verifier:
    def __init__(self,text): self.text=text; self.calls=0
    def create_stream(self): return S(accept_waveform=lambda *a:None,result=S(text=self.text))
    def decode_stream(self,stream): self.calls+=1


@pytest.mark.parametrize('a,b',[('1.5','15'),('-5','5'),('now here','nowhere'),('không ăn','khôngăn'),('50%','50'),("can't",'cant'),('你好？不是','你好不是')])
def test_timing_requires_lexical_agreement(a,b):
    assert not _timing_agreement([row(0,1,a)],[row(0,1,b)])


@pytest.mark.parametrize('a,b',[('Xin chào!','xin chào'),('你好','你好。'),('Café','Cafe\u0301')])
def test_presentation_agreement_preserved(a,b):
    assert _timing_agreement([row(0,1,a)],[row(0,1,b)])


def test_safe_segment_splits():
    assert _timing_agreement([row(0,2,'你好')],[row(0,1,'你'),row(1,2,'好')])
    assert _timing_agreement([row(0,2,'now here')],[row(0,1,'now'),row(1,2,'here')])
    assert not _timing_agreement([row(0,2,'15')],[row(0,1,'1'),row(1,2,'5')])


def test_gap_and_raw_checkpoint_replay(tmp_path):
    wav=pcm(tmp_path); cp=tmp_path/'cache'; report={}
    opts=dict(speech_spans=[(0,16000)],checkpoint=cp,report=report)
    m=Model([[row(0,1,'-50')],[row(0,1,'50')]])
    assert recover_gaps(m,wav,[],'vi',10,{'beam_size':4},**opts)==[]
    assert report['unresolved']==1 and m.calls==2
    # Both raw hypotheses remain cacheable; new agreement is recomputed.
    m=Model([])
    assert recover_gaps(m,wav,[],'vi',10,{'beam_size':4},**opts)==[]
    assert report['unresolved']==1 and report['pass_hits']==2 and m.calls==0


def test_retry_preserves_original(tmp_path):
    wav=pcm(tmp_path); old=row(1,2,'1.5',-1.5); report={}
    # singleton retry reads exactly the original interval (or padded context)
    m=Model([[row(.2,1.0,'15',-.1)]])
    assert retry_segments(m,wav,[old],'vi',{'beam_size':4},10,report=report)==[old]
    assert m.calls==1 and report['accepted']==0


def test_lean_recall_rejects_conflict(tmp_path):
    p=pcm(tmp_path); m=Model([[row(.1,.4,'1.5')],[row(.1,.4,'15')]])
    out,report=recover_selectively(m,p,[],'vi',10,{'beam_size':3},[(16000,32000)])
    assert not out and report['unresolved'] and m.calls==2


def test_legacy_recall_rejects_conflict(tmp_path):
    p=pcm(tmp_path,1); m=Model([[row(.1,.4,'now here')],[row(.1,.4,'nowhere')]])
    out,report=audit_coverage(m,p,p,[],'en',1,{'beam_size':6})
    assert not out and report['unresolved'] and m.calls==2


def test_independent_recall_rejects_conflict(tmp_path):
    p=pcm(tmp_path); report=dict(independent_checked=0,independent_recovered=0,recovered=0,unresolved=[dict(start=0,end=1)])
    v=Verifier('15')
    assert confirm_pending([],[(0,1,[[row(.1,.4,'1.5')]])],p,v,report)==[]
    assert report['unresolved'] and v.calls==1


def test_independent_gap_rejects_conflict(tmp_path):
    report={}; v=Verifier('5')
    assert verify_recovered([row(0,1,'-5')],[],pcm(tmp_path),v,report=report)==[]
    assert report['unresolved']==1 and v.calls==1


def test_old_independent_acceptance_not_reused(tmp_path):
    from vnvoice.asr_checkpoint import rows_digest, save_stage
    p=pcm(tmp_path); cp=tmp_path/'cache'; cue=row(0,1,'-5')
    digest=rows_digest([cue],10)
    with wave.open(str(p),'rb') as f: data=f.readframes(16000)
    key=sha256(data+repr(('independent-gap-v1','vi',digest,0,16000)).encode()).hexdigest()
    save_stage(cp,'gap-pass-'+key,[cue],'vi',10,upstream=key)
    v=Verifier('5'); report={}
    assert verify_recovered([cue],[],p,v,checkpoint=cp,language='vi',report=report)==[]
    assert report['cache_hits']==0 and v.calls==1


def test_existing_row_reports_content_conflict():
    assert compare_existing(row(0,1,'-5'),[row(0,1,'5')],0)=='content_conflict'


def test_stale_timing_hint_not_relocated():
    c=Cue(1000,2000,'15'); r=dict(cue_start_ms=1000,cue_end_ms=2000,original='1.5',hint_start_ms=10,hint_end_ms=3500)
    assert matching_cues([c],[r])==(set(),1)
    assert review_margins([c],[c],[r],{})=={}


@pytest.mark.parametrize('a,b,c',[('1.5','15','15'),('你好','你？好','你好'),('你好吗','你？好吗','你？好吗')])
def test_multi_engine_consensus_rejects_collapsed_text(a,b,c):
    assert decide(a,b,c)=='review'


def test_joined_candidate_retains_boundaries():
    from vnvoice.recognition_agreement import joined_text
    assert joined_text([row(0,1,'Không'),row(1,2,'ăn')])=='Không ăn'
    assert joined_text([row(0,1,'你'),row(1,2,'好')])=='你好'


def test_invalid_verifier_candidate_remains_unresolved(tmp_path):
    report={}
    assert verify_recovered([row(1,0,'wrong')],[],pcm(tmp_path),None,report=report)==[]
    assert report['unresolved']==1 and report['calls']==0


def test_legacy_aggregate_revalidated(tmp_path,monkeypatch):
    import sys
    import json
    from vnvoice import subtitle_ai, model_manager, asr_runtime, adaptive_asr, asr_recovery
    from vnvoice.asr_checkpoint import save_stage, load_stage, rows_digest
    source=tmp_path/'source.mp4'; source.write_bytes(b'fake')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'm')
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a: {'ready':True,'path':str(model)})
    def extract(source,target,cancel=None):
        with wave.open(str(target),'wb') as f:
            f.setparams((1,2,16000,0,'NONE','')); f.writeframes(bytes(64000))
        return {}
    monkeypatch.setattr(asr_runtime,'extract_audio',extract)
    calls=[]
    class Engine:
        def __init__(self,*a,**k): pass
        def transcribe(self,*a,**k):
            calls.append('primary');return iter([row(.1,1,'八戒')]),S(language='zh')
    monkeypatch.setitem(sys.modules,'faster_whisper',S(WhisperModel=Engine))
    monkeypatch.setattr(adaptive_asr,'retry_segments',lambda model,wav,rows,*args,**kwargs: calls.append('retry') or rows)
    def gap(model,wav,rows,*args,**kw):
        calls.append('gap');kw['report'].update(status='checked',deferred=0,unresolved=0,budget_denied=0);return rows
    monkeypatch.setattr(asr_recovery,'recover_gaps',gap)
    cache=tmp_path/'cache'
    opts=dict(language='zh',recognition_mode='precise',alignment_mode='fast',checkpoint_dir=cache)
    first=subtitle_ai.transcribe_video(str(source),**opts)
    assert subtitle_ai.transcribe_video(str(source),**opts)==first
    assert calls==['primary','retry','gap']
    # Simulate a valid legacy aggregate in the current namespace. Its checksum
    # is sound, but the conclusion predates the lexical admission policy.
    aggregate=next(cache.rglob('verified.json'))
    save_stage(aggregate.parent,'verified',[row(.1,1,'八戒'),row(1,1.5,'错误')],'zh',2.)
    assert subtitle_ai.transcribe_video(str(source),**opts)==first
    assert calls==['primary','retry','gap','gap']
    # Simulate a valid legacy retry stage. Keep primary and raw evidence.
    retry=next(cache.rglob('retry-rc727.json'))
    raw=load_stage(retry.parent,'primary',2.)[0]
    save_stage(retry.parent,'retry-rc727',raw,'zh',2.,upstream=rows_digest(raw,2.),route='deferred:0')
    assert subtitle_ai.transcribe_video(str(source),**opts)==first
    assert calls==['primary','retry','gap','gap','retry','gap']
