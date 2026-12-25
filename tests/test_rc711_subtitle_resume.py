from vnvoice.completion_pipeline import CompletionPipeline, save_pipeline, restore_pipeline


def test_resume_only_reopens_unfinished_recovery(tmp_path):
    run = CompletionPipeline(['scan','timing','recover','retiming','deep'], False, {'timing':12,'recover':20,'retiming':3,'deep':30})
    key='c'*64
    assert save_pipeline(tmp_path,key,run)
    run=restore_pipeline(tmp_path,key)
    assert run.resume_pending([(0,1000),(2000,3000)],[(0,1000)])
    assert run.completed==['scan','timing','retiming','deep']
    assert run.elapsed=={'timing':12,'retiming':3,'deep':30}
    assert run.next_stage({'stage':'recover','gaps':[(2000,3000)]},has_cues=True)=='recover'
    run.mark('recover',changed=True)
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True)=='retiming'
    run.mark('retiming')
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True)=='deep'


def test_no_change_preserves_content():
    run=CompletionPipeline(['timing','recover','deep'])
    assert run.resume_pending([(0,1000)],[])
    run.mark('recover',changed=False)
    assert run.next_stage({'stage':'recover','gaps':[(0,1000)]},has_cues=True)=='finish'


def test_full_attempt_does_not_reopen():
    run=CompletionPipeline(['timing','recover','deep'])
    assert not run.resume_pending([(0,1000)],[(0,500),(500,1000)])
    assert run.completed==['timing','recover','deep']


def test_missing_map_does_not_clear_recovery():
    run=CompletionPipeline(['recover'])
    assert not run.resume_pending(None,[])


def test_resume_preserves_pending_retiming():
    run=CompletionPipeline(['timing','recover'],True)
    assert run.resume_pending([(0,1000)],[])
    run.mark('recover',changed=False)
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True)=='retiming'


def test_changed_timing_reopens_content_review():
    run=CompletionPipeline(['timing','recover','deep'], True)
    run.mark('retiming',changed=True)
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True)=='deep'
