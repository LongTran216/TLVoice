"""Read-only speaker workspace metrics and explicit UI presets."""
from .speech_timing import retry_rows


def label_metrics(labels):
    labels = [str(label or '').strip() for label in labels]
    unknown = set(retry_rows(labels))
    assigned = [label for i, label in enumerate(labels) if i not in unknown]
    return len(set(assigned)), len(assigned), len(unknown)


def preset_options(name):
    if name not in ('fast', 'balanced', 'deep'):
        return None
    return dict(classify=name != 'fast', cast=name != 'fast',
                review=name != 'fast', open_review=name == 'deep')


# Function names alone are ambiguous: subtitle and speaker reviews both use
# managed_review. Match module and name so other jobs never drive this panel.
_SPEAKER_STAGES = {
    ('unified_av_workspace', 'review_unified_project'): 'Đối chứng tổng hợp',
    ('visual_speaker_workspace', 'review_visual_project'): 'Kiểm chứng hình ảnh',
    ('speaker_diarization', 'diarize_video'): 'Nhận diện người nói',
    ('voice_classifier', 'analyze_cues'): 'Phân tích chất giọng',
    ('main', '_video_gender_mode_worker'): 'Phân tích mẫu giọng',
    ('main', '_video_analyze_casting_worker'): 'Phân tích mẫu giọng',
    ('speaker_context_review', 'managed_review'): 'AI kiểm chứng ngữ cảnh',
    ('speaker_acoustic_workspace', 'review_project_audio'): 'Đối chứng danh tính',
}


def speaker_stage(fn):
    module = getattr(fn, '__module__', '')
    name = getattr(fn, '__name__', '')
    if module == '__main__':
        module = 'main'
    elif module.startswith('vnvoice.'):
        module = module.rsplit('.', 1)[-1]
    else:
        return None
    return _SPEAKER_STAGES.get((module, name))


def stage_progress(done, total):
    """Per-stage progress only; 100% reserved for completed worker callback."""
    if total <= 0:
        return None
    return max(0, min(999, round(1000 * done / total)))


def stage_status(stage, state, next_stage=None):
    if state == 'completed':
        if next_stage:
            return 'Chờ bước tiếp theo · ' + next_stage
        return 'Đã kết thúc bước · ' + stage + ' · xem kết quả'
    prefixes = {'running': 'Đang xử lý', 'waiting': 'Chờ tài nguyên',
                'cancelling': 'Đang yêu cầu dừng', 'stopped': 'Đã dừng',
                'ram_pause': 'Tạm dừng · RAM thấp', 'failed': 'Lỗi · có thể thử lại'}
    return prefixes.get(state, 'Sẵn sàng') + ' · ' + stage


def binding_visible(label, voice, query='', mode='all'):
    """Filter presentation only; never remove a binding or change its voice."""
    label = str(label or '').strip()
    if str(query or '').strip().casefold() not in label.casefold():
        return False
    if mode == 'unbound':
        return not voice
    if mode == 'unknown':
        return bool(retry_rows([label]))
    return True


def next_role_row(labels, role, current=-1):
    """Return next matching row, wrapping once; -1 means no match."""
    role = str(role or '').strip()
    if not role:
        return -1
    matches = [i for i, label in enumerate(labels) if str(label or '').strip() == role]
    return next((i for i in matches if i > current), matches[0] if matches else -1)


def binding_refresh_plan(speakers, voice_names, saved, current, previous_signature=None):
    """Stable inventory identity; restore explicit saved choices before widget reuse."""
    signature = (tuple(speakers), tuple(voice_names))
    valid = set(signature[1])
    desired = {}
    for speaker in signature[0]:
        value = saved.get(speaker, current.get(speaker, ''))
        desired[speaker] = value if value in valid else ''
    return signature, desired, signature != previous_signature
