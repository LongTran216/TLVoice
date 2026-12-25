from vnvoice.completion_pipeline import CompletionPipeline,save_pipeline,restore_pipeline
import pytest
KEY='a'*64

@pytest.mark.parametrize('reason',['budget','incomplete','no_progress','attempted'])
def test_pending_recovery_not_persisted(tmp_path,reason):
    run=CompletionPipeline(); run.mark('timing',elapsed=1)
    assert not run.finish_recovery(reason,[(0,1000),(2000,3000)],[(0,1000)])
    run.mark('recover',elapsed=3);run.mark('deep',elapsed=2)
    assert run.next_stage({'stage':'recover','gaps':[(2000,3000)]},has_cues=True)=='finish'
    assert save_pipeline(tmp_path,KEY,run)
    restored=restore_pipeline(tmp_path,KEY)
    assert restored.completed==['timing','deep']
    assert restored.elapsed=={'timing':1,'deep':2}
    assert restored.next_stage({'stage':'recover','gaps':[(2000,3000)]},has_cues=True)=='recover'

@pytest.mark.parametrize('gaps,attempted',[([],[]), ([(0,1000)],[(0,500),(500,1000)])])
def test_confirmed_stage_persists(tmp_path,gaps,attempted):
    run=CompletionPipeline(); assert run.finish_recovery('budget',gaps,attempted)
    run.mark('recover'); assert save_pipeline(tmp_path,KEY,run)
    assert restore_pipeline(tmp_path,KEY).completed==['recover']

def test_pending_edits_preserve_retiming_requirement(tmp_path):
    run=CompletionPipeline();run.mark('timing');run.finish_recovery('budget',[(1000,2000)],[]);run.mark('recover',changed=True)
    assert save_pipeline(tmp_path,KEY,run)
    restored=restore_pipeline(tmp_path,KEY)
    assert restored.timing_dirty and restored.completed==['timing']
