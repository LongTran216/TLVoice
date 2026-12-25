from vnvoice.completion_pipeline import CompletionPipeline, save_pipeline, restore_pipeline


def test_recovery_invalidates_prior_timing_once(tmp_path):
    run=CompletionPipeline(['timing'])
    run.mark('recover',changed=True,elapsed=2.5)
    status={'stage':'verify','gaps':[]}
    assert run.next_stage(status,has_cues=True)=='retiming'
    key='a'*64
    assert save_pipeline(tmp_path,key,run)
    run=restore_pipeline(tmp_path,key)
    assert run.timing_dirty and run.elapsed=={'recover':2.5}
    run.mark('retiming',changed=True,elapsed=1.0)
    assert not run.timing_dirty
    assert run.next_stage(status,has_cues=True)=='deep'
    run.mark('deep')
    assert run.next_stage(status,has_cues=True)=='finish'


def test_no_change_does_not_repeat_timing():
    run=CompletionPipeline(['timing'])
    run.mark('recover',changed=False)
    assert run.next_stage({'stage':'verify','gaps':[]},has_cues=True)=='deep'


def test_corrupt_metrics_rejected(tmp_path):
    from vnvoice.completion_checkpoint import _write
    key='b'*64
    assert _write(tmp_path,'pipeline',key,{'completed':['timing'],'elapsed':{'timing':-1}})
    assert restore_pipeline(tmp_path,key).completed==[]
