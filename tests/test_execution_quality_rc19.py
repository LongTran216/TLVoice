import pytest
from vnvoice.quality_center import recent, audio_output_evidence
from vnvoice.gui_task_runtime import gui_task_scope, TaskBusy

def test_execution_reports(tmp_path):
    with gui_task_scope('tts', tmp_path):
        with pytest.raises(TaskBusy):
            with gui_task_scope('other', tmp_path): pass
    with pytest.raises(ValueError):
        with gui_task_scope('render', tmp_path): raise ValueError('private token')
    with pytest.raises(InterruptedError):
        with gui_task_scope('asr', tmp_path): raise InterruptedError('private path')
    root=tmp_path/'projects'/'quality_reports'
    rows=recent(root)
    assert {r['status'] for r in rows} == {'blocked','completed','failed','cancelled'}
    assert all('private' not in p.read_text() for p in root.glob('*.json'))
    assert all(r['scope'].startswith('execution only') for r in rows)

def test_audio_metadata(tmp_path):
    import numpy as np
    import soundfile as sf
    p=tmp_path/'out.wav'; sf.write(p,np.zeros(1600),16000)
    issues, metrics=audio_output_evidence(p)
    assert not issues and metrics['frames']==1600 and metrics['duration']==pytest.approx(.1)


def test_filter_before_limit(tmp_path):
    from vnvoice.quality_center import execution_report
    execution_report(tmp_path, 'old', 'failed')
    for i in range(5): execution_report(tmp_path, 'new', 'completed')
    assert recent(tmp_path, limit=1, status='failed')[0]['task']=='old'
