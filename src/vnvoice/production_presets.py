"""Local, scope-specific production defaults. Never persist source-specific ROI.

Presets are suggestions, not executable queue manifests; first use requires
explicit dialog acceptance. Each scope is replaced atomically and independently.
"""
import json
import logging
from pathlib import Path

from .atomic_storage import write_json
from .config import DATA_DIR

SCHEMA = 1
MAX_BYTES = 65536
SCOPES = ('video', 'batch')
BOOL_FIELDS = frozenset(('dub_pronunciation', 'use_cast_voices', 'dub_quality_check',
    'normalize_source_audio', 'auto_check_source_audio', 'asr_gap_recovery',
    'speaker_split_clusters', 'remove_motion_aware', 'burn', 'dub', 'speakers',
    'precise_asr', 'hardware', 'mix_original'))
LANGUAGES = ('zh', 'en', 'vi', 'ja', 'ko')
ENUM_FIELDS = {
    'language': ('auto', *LANGUAGES), 'target': ('', *LANGUAGES),
    'recognition_mode': ('adaptive', 'speech_first', 'speech_first_speaker', 'precise'),
    'model_size': ('small', 'medium', 'large-v3-turbo', 'large-v3'),
    'asr_audio_enhancement': ('recall_auto', 'off', 'speech_band', 'noise_light'),
    'speaker_mode': ('speaker', 'gender', 'combined'),
    'speaker_classifier_variant': ('v1', 'v2'),
    'encoding': ('balanced', 'quality', 'compact', 'compat'),
    'removal_method': ('balanced', 'pro'),
}
TEXT_LIMITS = {'asr_glossary': 8192, 'translation_model': 256, 'voice': 512}


def _path(scope, directory):
    if scope not in SCOPES:
        raise ValueError('Unknown production preset scope')
    return Path(DATA_DIR if directory is None else directory) / f'production-preset-{scope}.json'


def clean_preset(options):
    if not isinstance(options, dict):
        raise ValueError('Invalid production preset')
    clean = {}
    for key in BOOL_FIELDS:
        if key in options:
            if type(options[key]) is not bool:
                raise ValueError(f'Invalid {key}')
            clean[key] = options[key]
    for key, allowed in ENUM_FIELDS.items():
        if key in options:
            if not isinstance(options[key], str) or options[key] not in allowed:
                raise ValueError(f'Invalid {key}')
            clean[key] = options[key]
    for key, limit in TEXT_LIMITS.items():
        if key in options:
            if not isinstance(options[key], str) or len(options[key]) > limit:
                raise ValueError(f'Invalid {key}')
            clean[key] = options[key]
    if 'speaker_count' in options:
        count = options['speaker_count']
        if type(count) is not int or not 0 <= count <= 12:
            raise ValueError('Invalid speaker_count')
        clean['speaker_count'] = count
    if 'voice_map' in options:
        mapping = options['voice_map']
        if not isinstance(mapping, dict) or any(k not in ('Nam (ước lượng)', 'Nữ (ước lượng)') or not isinstance(v,str) or len(v)>512 for k,v in mapping.items()):
            raise ValueError('Invalid voice_map')
        clean['voice_map'] = dict(mapping)
    if not clean or not (clean.get('burn') or clean.get('dub')):
        raise ValueError('Invalid production outputs')
    if clean.get('normalize_source_audio') and clean.get('auto_check_source_audio'):
        raise ValueError('Conflicting audio normalization')
    # Source, paths, ROI, credentials and any unknown fields never enter storage.
    clean.update(remove=False, region=None)
    return clean


def save_production_preset(scope, options, *, directory=None):
    target = _path(scope, directory)
    clean = clean_preset(options)
    payload = {'schema': SCHEMA, 'scope': scope, 'options': clean}
    if len(json.dumps(payload, ensure_ascii=False, indent=2).encode('utf-8')) > MAX_BYTES:
        raise ValueError('Production preset too large')
    return write_json(target, payload, indent=2, create_parent=True, durable=True)


def load_production_preset(scope, *, directory=None):
    target = _path(scope, directory)
    try:
        with target.open('rb') as stream:
            raw = stream.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Production preset too large')
        payload = json.loads(raw)
        if not isinstance(payload, dict) or type(payload.get('schema')) is not int or payload['schema'] != SCHEMA or payload.get('scope') != scope:
            raise ValueError('Unknown production preset format')
        return clean_preset(payload.get('options'))
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError):
        logging.warning('Không đọc được mẫu cấu hình sản xuất %s', scope, exc_info=True)
        return None


def source_bound_options(options, source, approved_signature):
    """Return (initial options, requires confirmation) for current video.

    New/replaced sources cannot inherit a previous video's removal rectangle.
    Other settings remain available for the confirmation dialog.
    """
    if options is None:
        return None, True
    if not options.get('remove'):
        return dict(options), False
    from .media_integrity import source_unchanged
    if approved_signature is not None and source_unchanged(source, approved_signature):
        return dict(options), False
    return dict(options, remove=False, region=None), True
