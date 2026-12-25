from vnvoice.subtitle_quality_gate import evaluate, recommend

def run(**changes):
    args=dict(status={'gaps':[],'total_ms':2000},plan={},evidence={0:'match'},audit={},timing={'unchanged':1},hints=[],word_report={'total':2},matched_cues=1,total=1)
    args.update(changes)
    return evaluate(**args)

def test_ready_is_technical_only():
    assert run()['ready']
    assert not run(word_report=None)['ready']
    assert not run(matched_cues=0)['ready']

def test_missing_and_empty_maps():
    assert not run(status={'gaps':None})['ready']
    assert not run(status={'gaps':[],'total_ms':0})['ready']

def test_warnings_and_pending():
    for changes in ({'hints':[1]},{'timing':{'proposed':1}},{'evidence':{0:'unknown'}},{'word_report':{'total':2,'partial':1}},{'plan':{'eligible':1}}):
        assert not run(**changes)['ready']

def test_recommend_available():
    gate=run(status={'gaps':[(1,2)]},hints=[1])
    assert recommend(gate,[('audit','','')],('export','fallback'))[0]=='audit'
    assert recommend(gate,[('recover','','')],('export','fallback'))[0]=='recover'
