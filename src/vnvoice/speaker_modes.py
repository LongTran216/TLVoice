"""Conservative acoustic voice presentation labels, not gender identity."""

import math

MODES = ('speaker', 'gender', 'combined')


def _voice_group(profile):
    """Never turn weak pitch evidence into a confident binary label."""
    try:
        confidence = float(getattr(profile, 'confidence', 0.0))
    except (TypeError, ValueError, OverflowError):
        confidence = 0.0
    if profile is None or not math.isfinite(confidence) or not 0.65 <= confidence <= 1.0:
        return 'Chưa xác định'
    presentation = str(getattr(profile, 'presentation', ''))
    if presentation.startswith('Thiên nam'):
        return 'Nam (ước lượng)'
    if presentation.startswith('Thiên nữ'):
        return 'Nữ (ước lượng)'
    return 'Chưa xác định'


def render_speaker_labels(speakers, profiles, mode):
    """One output per cue; never merge speakers before clustering."""
    if mode not in MODES:
        raise ValueError('Chế độ phân vai không hợp lệ')
    from .speaker_director_pro import profile_groups
    groups = {key: {'male': 'Nam (ước lượng)', 'female': 'Nữ (ước lượng)'}.get(value, 'Chưa xác định')
              for key, value in profile_groups(profiles).items()}
    labels = []
    for speaker in speakers:
        speaker = str(speaker).strip() or 'Chưa rõ'
        if mode == 'speaker':
            labels.append(speaker)
        else:
            group = groups.get(speaker, 'Chưa xác định')
            if speaker == 'Chưa rõ':
                group = 'Chưa xác định'
            labels.append(group if mode == 'gender' else f'{speaker} · {group}')
    return labels


def conservative_labels(cues, turns, profiles=(), mode='speaker'):
    """Shared GUI/batch policy: refuse ambiguous or conflicting cue assignments."""
    from .speaker_quality import assess_cues
    assessments = assess_cues(cues, turns, conservative=True)
    speakers = [a.speaker if not a.ambiguous and not a.overlap else 'Chưa rõ' for a in assessments]
    return render_speaker_labels(speakers, profiles, mode), assessments
