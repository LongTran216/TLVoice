from vnvoice.task_dashboard import status_guidance, merge_task_history
from vnvoice.tts_memory import policy_summary, MIB


def test_task_status_guidance_has_actionable_steps():
    explanation, next_step = status_guidance('needs_review')
    assert 'kiểm tra' in explanation.lower()
    assert 'phê duyệt' in next_step.lower()
    explanation, next_step = status_guidance('paused', error_type='TTSMemoryPause')
    assert 'RAM' in explanation
    assert 'checkpoint' in next_step


def test_task_history_includes_guidance_and_preserves_audit_only_semantics():
    audit = [{
        'payload': {'scope': 'GUI execution audit; not replayable'},
        'state': 'paused', 'kind': 'tts', 'created_at': '2026-12-18T10:00:00',
        'checkpoint': {'publication_state': 'not_published'}, 'error': 'TTSMemoryPause',
        'volatile': True,
    }]
    rows = merge_task_history([], audit)
    assert len(rows) == 1
    assert 'không tự chạy lại' in rows[0]['output_path']
    assert 'RAM' in rows[0]['explanation']
    assert 'checkpoint' in rows[0]['next_step']


def test_tts_policy_summary_is_transparent_and_quality_preserving():
    text = policy_summary({'available': 2500*MIB, 'total': 8*1024**3}, loaded=False)
    assert 'ONNX/CPU' in text
    assert '2.0' not in text  # threshold is rendered in MiB, not guessed as GiB
    assert 'không giảm precision' in text.lower()
