"""Explicit opt-in emotional dubbing with input integrity checks."""

def emotion_inputs(config):
    if not (config.emotion_bank or config.transfer_dynamics):
        return []
    if not config.dub or config.dub_alignment in ('off', 'natural_no_overlap'):
        raise ValueError('Cảm xúc và bám nhịp cần lồng tiếng và bật căn khớp.')
    if not config.emotion_bank:
        return []
    from .autonomous import signature
    from .emotional_dubbing import load_bank
    from .db import get_voice
    bank = load_bank(config.emotion_bank)
    names = sorted({name for variants in bank.values() for name in variants.values()})
    return [signature(config.emotion_bank), *[[name, signature(get_voice(name)['reference_path'])] for name in names]]

def emotion_kwargs(config, source):
    if not (config.emotion_bank or config.transfer_dynamics):
        return {}
    return dict(prosody_source=source, emotion_bank=config.emotion_bank or None,
                emotion_language=config.language, transfer_dynamics=config.transfer_dynamics)


def representative_cue(cues, role):
    """Prefer a nonoverlapping, reasonably short sample; never invent confidence."""
    candidates = [c for c in cues if c.speaker == role and 400 <= c.end_ms-c.start_ms <= 15000
                  and not any(o is not c and o.start_ms < c.end_ms and c.start_ms < o.end_ms for o in cues)]
    return min(candidates, key=lambda c: (abs(c.end_ms-c.start_ms-3500), c.start_ms), default=None)
