from vnvoice.asr_checkpoint import save_stage,load_stage
from vnvoice.recovery_policy import DecodeBudget
from test_rc894_recovery_director import run
from test_rc659_strategy_dashboard import source
from test_rc356_deep_recall import Model,row


def test_optional_route_preserves_old_checkpoint_api(tmp_path):
    save_stage(tmp_path,'a',[],'zh',2,route='speech_band')
    assert load_stage(tmp_path,'a',2)==([], 'zh')
    assert load_stage(tmp_path,'a',2,include_route=True)==([], 'zh','speech_band')
    save_stage(tmp_path,'b',[],'zh',2)
    assert load_stage(tmp_path,'b',2,include_route=True)==([], 'zh',None)


def test_resumed_raw_retry_retains_strategy_evidence(tmp_path):
    p=source(tmp_path/'a.wav');cp=tmp_path/('a'*64)
    first=run(p,Model([[]]),[(1000,1500)],DecodeBudget(1,10),cp)
    assert first.deep_report['raw_retry_calls']==0
    m=Model([[row(.6,1.1,'raw')]])
    second=run(p,m,[(1000,1500)],DecodeBudget(1,10),cp)
    assert len(m.calls)==1
    assert second.deep_report['cached_primary_route_hits']==1
    assert second.deep_report['raw_coverage_gain_ms']==500
    assert len(second.deep_report['verified_strategy_candidates'])==1
    assert sum(v['attempts'] for v in second.deep_report['adaptive_raw_memory'].values())==1
    replay=run(p,Model([]),[(1000,1500)],DecodeBudget(0,0),cp)
    assert replay==second
    assert not replay.deep_report['adaptive_raw_memory']


def test_legacy_route_restored_without_extra_decode(tmp_path):
    import json
    from vnvoice.asr_checkpoint import _checksum
    p=source(tmp_path/'a.wav');cp=tmp_path/('b'*64)
    run(p,Model([[]]),[(1000,1500)],DecodeBudget(1,10),cp)
    for path in cp.glob('gap-context-*.json'):
        data=json.loads(path.read_text());data.pop('route',None);data.pop('checksum');data['checksum']=_checksum(data);path.write_text(json.dumps(data))
    m=Model([[row(.6,1.1,'raw')]])
    out=run(p,m,[(1000,1500)],DecodeBudget(1,10),cp)
    assert len(m.calls)==1
    assert out.deep_report['legacy_primary_route_restored']==1
    assert len(out.deep_report['verified_strategy_candidates'])==1
