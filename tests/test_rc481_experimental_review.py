import pytest
from vnvoice.experimental_review_audit import evaluate
from vnvoice.video_tools import Cue
from vnvoice.subtitle_context_review import review
from test_rc479_speaker_context import fixture,call

END='http://127.0.0.1:8080/v1/chat/completions'
def test_invalid_batch_atomic():
    cues=[Cue(0,1000,'hello'),Cue(1000,2000,'hello')]
    r=review(cues,endpoint=END,model='test',request=lambda *a:{'results':[dict(id=2,quote='hello',replacement='hi',reason='x'),dict(id=99)]})
    assert r['reviewed']==0 and r['unreviewed']==1 and not r['suggestions'] and not r['reviewed_source']

def test_speaker_warning_passed():
    r=fixture();r['rows'][0]['reason']='identity_rival'
    def req(e,m,p):
        assert p['acoustic_warnings']==[dict(row=1,reason='identity_rival')]
        return {'results':[]}
    assert call(r,req)['reviewed_rows']==[1]

@pytest.mark.parametrize('mode',['subtitle','speaker'])
def test_audit(mode):
    rows=[dict(row=i,text='hello',start_ms=i*1000,end_ms=(i+1)*1000) for i in range(1,6)]
    expected=['hi','hello','hi','hello','hi'] if mode=='subtitle' else ['narration','none','turn_change','none','narration']
    ref=dict(mode=mode,rows=[dict(r,expected=e) for r,e in zip(rows,expected)])
    suggestions=[]
    for i in [1,2]:
        r=rows[i-1]; suggestions.append(dict(id=i,row=i,start_ms=r['start_ms'],end_ms=r['end_ms'],text=r['text'],quote='hello',replacement='hi',kind='narration'))
    report=dict(reviewed_rows=[1,2,3,4],reviewed_source=rows[:4],reviewed=4,suggestions=suggestions,calls=1)
    result=evaluate(ref,report)
    assert result['correct_changes']==result['regressions']==result['missed_changes']==result['correct_unchanged']==1
    assert result['baseline_exact']==result['proposed_exact']==.5 and result['coverage']==.8
    rows[2]['text']='different'
    with pytest.raises(ValueError):evaluate(ref,report)

@pytest.mark.parametrize('exc',[InterruptedError('cancel'),RuntimeError('not ready')])
def test_runtime_error(exc):
    def req(*a):raise exc
    if isinstance(exc,InterruptedError):
        with pytest.raises(InterruptedError):call(fixture(),req)
    else:assert call(fixture(),req)['failed']
