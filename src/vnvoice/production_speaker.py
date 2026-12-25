"""Validated speaker options shared by queued production jobs."""
import os


def speaker_options(config):
    count = config.speaker_count
    variant = config.speaker_classifier_variant
    split = config.speaker_split_clusters
    if type(count) is not int or not 0 <= count <= 12:
        raise ValueError('Số người nói phải từ 0 đến 12.')
    if variant not in (None, 'v1', 'v2'):
        raise ValueError('Model chất giọng không hợp lệ.')
    if split is not None and type(split) is not bool:
        raise ValueError('Tùy chọn sửa cụm không hợp lệ.')
    if not config.speakers:
        return {}, {}
    # Resolve legacy environment settings once per run; fixed count always wins.
    diarization = {'num_speakers': count, 'split_clusters': not count and (split if split is not None else os.environ.get('VNVOICE_EXPERIMENTAL_SPEAKER_SPLIT') == '1')}
    classifier = {'variant': variant or os.environ.get('VNVOICE_VOICE_CLASSIFIER_VARIANT', 'v1')}
    return diarization, classifier if config.speaker_mode != 'speaker' else {}


def prune_speaker_defaults(settings):
    for key, default in (('speaker_count', 0), ('speaker_classifier_variant', None), ('speaker_split_clusters', None)):
        if settings.get(key) == default or not settings.get('speakers'):
            settings.pop(key, None)
