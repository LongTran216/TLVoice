from vnvoice.completion_pipeline import CompletionPipeline, save_pipeline, restore_pipeline
from vnvoice.subtitle_deep_review import plan_review
from vnvoice.acoustic_acceptance import gap_triage
from vnvoice.video_tools import Cue
import pytest

@pytest.mark.parametrize('count',[33,80,150])
def test_resume_review_next_batch(tmp_path,count):
    cues=[Cue(i*2000,i*2000+1000,'hello') for i in range(count)]
    spans=[(c.start_ms,c.end_ms) for c in cues]
    first=plan_review(cues,spans,count*2000)
    checked={i for i,_,_ in first['regions']}
    run=CompletionPipeline(['timing','deep'],False,{'timing':1,'deep':2})
    key='a'*64
    assert save_pipeline(tmp_path,key,run)
    run=restore_pipeline(tmp_path,key)
    assert run.reopen_content()
    assert run.completed==['timing'] and run.elapsed=={'timing':1}
    second=plan_review(cues,spans,count*2000,checked=checked)
    assert second['eligible']==count-32
    assert not checked.intersection(i for i,_,_ in second['regions'])
    status={'stage':'verify','gaps':[]}
    assert run.next_stage(status,has_cues=True,needs_content=bool(second['regions']))=='deep'
    run.mark('deep')
    assert run.next_stage(status,has_cues=True,needs_content=True)=='finish'


def test_no_extra_review_when_all_checked():
    run=CompletionPipeline(['timing','deep'])
    assert run.reopen_content()
    assert not run.reopen_content()
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True,needs_content=False)=='finish'

@pytest.mark.parametrize('text,speaker,kind',[('Phụ đề mới','','isolated'),('Phụ đề mới','A','edge'),('actual','','edge')])
def test_placeholder_not_acoustic_boundary(text,speaker,kind):
    cues=[Cue(1000,2000,text,speaker=speaker)]
    result=gap_triage([(800,1000)],cues)
    assert result[kind]==1
    assert result[kind+'_ms']==200
