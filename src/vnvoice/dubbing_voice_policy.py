"""Select output voices independently of stored speaker identities."""
from dataclasses import replace


def effective_voice_options(use_cast, bindings, emotion_bank=''):
    """Return a snapshot; never mutate the project's casting or emotion bank."""
    return (dict(bindings or {}), emotion_bank or '') if use_cast else ({}, '')


def effective_production(config):
    """Ignore retired emotion options without modifying persisted legacy jobs."""
    changes = {}
    if config.emotion_bank:
        changes['emotion_bank'] = ''
    if config.transfer_dynamics:
        changes['transfer_dynamics'] = False
    if not config.use_cast_voices:
        changes['voice_map'] = None
    return replace(config, **changes) if changes else config
