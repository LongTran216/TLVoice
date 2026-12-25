import json
import threading
from types import SimpleNamespace as S

import pytest
from vnvoice.asr_consensus import apply_consensus


def row(a,b,score=-1.5,silence=.1,text='萧言来到这里'):
    return S(start=a,end=b,text=text,words=[],avg_logprob=score,no_speech_prob=silence,compression_ratio=1.)


@pytest.fixture
def engines(monkeypatch):
    from vnvoice import chinese_asr as ca, emotional_dubbing as ed
    calls=[]; loads=[]; resolutions=[]; missing=set()
    def resolve(engine,language):
        resolutions.append(engine)
        return ('none',None,'missing '+engine) if engine in missing else (engine,{'path':'fake'},'')
    monkeypatch.setattr(ca,'resolve_gap_verifier',resolve)
    monkeypatch.setattr(ca,'create_recognizer',lambda engine,*a:loads.append(engine) or engine)
    def analyse(wav,cues,engine,**kw):
        calls.append((engine,tuple(kw['indices'])))
        return [dict(row=i+1,reference_text='萧炎来到这里',event='speech') for i in kw['indices']]
    monkeypatch.setattr(ed,'analyse',analyse)
    return S(calls=calls,loads=loads,resolutions=resolutions,missing=missing)


def run(tmp_path,raw,**kw):
    p=tmp_path/'report.json'
    result=apply_consensus('fake',raw,'zh',p,**kw)
    return result,json.loads(p.read_text())


def test_overlap_cannot_starve_eligible_window(tmp_path,engines):
    raw=[row(0,24,-2.) for _ in range(5)]+[row(25,26)]
    out,rep=run(tmp_path,raw)
    assert out[:5]==raw[:5] and out[5].text=='萧炎来到这里'
    assert engines.calls==[('sensevoice',(5,)),('paraformer-zh',(5,))]
    assert rep['preflight_excluded']=={'overlap':5} and rep['planned_ms']==1000


def test_overlap_with_non_candidate_is_excluded(tmp_path,engines):
    raw=[row(0,2),row(1,3,-.1),row(3,4)]
    out,rep=run(tmp_path,raw)
    assert out[0] is raw[0] and out[1] is raw[1] and out[2].text=='萧炎来到这里'
    assert engines.calls==[('sensevoice',(2,)),('paraformer-zh',(2,))]


@pytest.mark.parametrize('silence',[.61,float('nan'),float('inf'),-1,'bad',True])
def test_uncertain_audio_never_loads_verifiers(tmp_path,engines,silence):
    raw=[row(0,1,silence=silence)]
    out,rep=run(tmp_path,raw)
    assert out==raw and not engines.loads and not engines.resolutions
    assert rep['preflight_excluded']=={'uncertain_original_audio':1}


@pytest.mark.parametrize('missing',['sensevoice','paraformer-zh'])
def test_missing_engine_avoids_both_loads(tmp_path,engines,missing):
    engines.missing.add(missing)
    raw=[row(0,1)]
    out,rep=run(tmp_path,raw)
    assert out==raw and not engines.loads
    assert rep['engine_readiness'][missing] is False
    assert rep['rows'][0]['reason']=='required_verifier_unavailable'


def test_quota_scans_past_unaffordable_top_100(tmp_path,engines):
    raw=[row(i*26,i*26+25,-2.) for i in range(100)]+[row(2600,2601)]
    out,rep=run(tmp_path,raw)
    assert out[-1].text=='萧炎来到这里'
    assert engines.calls[0][1]==(0,1,2,3,100)
    assert rep['planned_ms']==101000 and rep['budget_deferred']==96


def test_bad_confidence_is_ranked_safely(tmp_path,engines):
    raw=[row(0,1,score='bad'),row(1,2)]
    out,rep=run(tmp_path,raw)
    assert all(x.text=='萧炎来到这里' for x in out)
    assert rep['applied']==2


def test_invalid_and_empty_windows(tmp_path,engines):
    raw=[row(-1,0),row(1,2,text='!!!'),row(2,3)]
    out,rep=run(tmp_path,raw)
    assert out[:2]==raw[:2] and out[2].text=='萧炎来到这里'
    assert rep['preflight_excluded']=={'invalid_window':1,'empty_original_text':1}


def test_final_callback_cancel_preserves_old_report(tmp_path,engines):
    p=tmp_path/'report.json'; p.write_text('old',encoding='utf-8'); event=threading.Event()
    def progress(done,total,message):
        if done==total: event.set()
    with pytest.raises(InterruptedError):
        apply_consensus('fake',[row(0,1)],'zh',p,cancel=event,progress=progress)
    assert p.read_text()=='old'


def test_empty_callback_cancel_preserves_old_report(tmp_path,engines):
    p=tmp_path/'report.json'; p.write_text('old',encoding='utf-8'); event=threading.Event()
    with pytest.raises(InterruptedError):
        apply_consensus('fake',[],'zh',p,cancel=event,progress=lambda *a:event.set())
    assert p.read_text()=='old'


def test_independent_conflict_still_requires_review(tmp_path,engines,monkeypatch):
    from vnvoice import emotional_dubbing as ed
    monkeypatch.setattr(ed,'analyse',lambda w,c,e,**kw:[dict(row=i+1,reference_text='萧炎来到这里' if e=='sensevoice' else '萧岩来到这里',event='speech') for i in kw['indices']])
    raw=[row(0,1)]; out,rep=run(tmp_path,raw)
    assert out==raw and rep['rows'][0]['decision']=='review'
