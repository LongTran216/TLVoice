from test_rc121_coverage import pcm, row, Model
from vnvoice.coverage_asr import audit_coverage
from vnvoice.asr_runtime import phase_progress

def test_context_progress_and_inference_unchanged(pcm):
    args=(pcm,pcm,[row(1,2,'原文')],'zh',3,{'beam_size':6})
    a=Model(['','','好','好','','','','']); b=Model(['','','好','好','','','',''])
    events=[]
    _,r=audit_coverage(a,*args,contextual=True)
    _,s=audit_coverage(b,*args,contextual=True,progress=lambda d,t,m:events.append((d,t,m)))
    assert r['decode_calls']==s['decode_calls']==a.calls==b.calls
    assert r['recovered']==s['recovered']
    assert all(x[1]==events[0][1] for x in events)
    assert [x[0] for x in events]==sorted(x[0] for x in events)
    assert events[-1][0]==events[-1][1]
    assert any('nhóm 1/1' in x[2] and '1/2 Gốc' in x[2] for x in events)
    assert any('2/2 Giảm nhiễu' in x[2] for x in events)

def test_sentence_only_progress(pcm):
    events=[]
    audit_coverage(Model(['你快走','你快走']),pcm,pcm,[row(0,3,'你走')],'zh',3,{'beam_size':6},contextual=True,progress=phase_progress(lambda d,t,m:events.append((d,t,m)),800,835))
    assert events[0][0]==800 and events[-1][0]==835
    assert 800<events[1][0]<835
    assert 'nhóm 1/1' in events[0][2]
