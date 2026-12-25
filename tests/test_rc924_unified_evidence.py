from test_rc922_silent_padding import source,run,Model,row
from vnvoice.recovery_policy import DecodeBudget
import json


def test_multiple_pointer_fallback(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.4,.9,'new')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    pointer=next(cp.glob('*trimmed-v1.json'))
    valid=json.loads(pointer.read_text())
    pointer.write_text(json.dumps([[700,1800],valid]))
    m=Model([])
    second=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert second==first and not m.calls
    assert second.deep_report['trimmed_context_replay_hits']==1


def test_invalid_entries_do_not_hide_valid(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=source(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[row(.4,.9,'new')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    pointer=next(cp.glob('*trimmed-v1.json')); valid=json.loads(pointer.read_text())
    pointer.write_text(json.dumps([None,[True,1900],[0,3000],valid]))
    m=Model([]); second=run(p,m,[(1000,1500)],DecodeBudget(0,0),cp)
    assert second==first and not m.calls


def test_grouped_trimmed_reuse(tmp_path,monkeypatch):
    import vnvoice.acoustic_intelligence as acoustic
    import wave,numpy as np
    monkeypatch.setattr(acoustic,'recovery_view',lambda x:(x,'raw_fallback'))
    p=tmp_path/'a.wav'; cp=tmp_path/'cp'
    x=np.zeros(64000,dtype='<i2'); x[16000:24000]=1000; x[35200:43200]=1000
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    first=run(p,Model([[row(.4,.9,'first')]]),[(1000,1500)],DecodeBudget(1,1.3),cp)
    m=Model([])
    second=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert second==first and not m.calls
    assert second.deep_report['grouped_trimmed_replay_hits']==1
    assert second.deep_report['final_uncovered_ms']==500


def test_grouped_raw_reuse(tmp_path):
    from test_rc659_strategy_dashboard import source as speech
    p=speech(tmp_path/'a.wav'); cp=tmp_path/'cp'
    first=run(p,Model([[],[row(.6,1.1,'raw')]]),[(1000,1500)],DecodeBudget(2,10),cp)
    m=Model([])
    second=run(p,m,[(1000,1500),(2200,2700)],DecodeBudget(0,0),cp)
    assert second==first and not m.calls
    assert second.deep_report['grouped_raw_evidence_hits']==1
    assert second.deep_report['final_uncovered_ms']==500
