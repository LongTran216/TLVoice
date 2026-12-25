"""Shared subtitle color validation and static preview identity."""
import re


def caption_color(value, fallback):
    value = str(value).strip()
    return value.upper() if re.fullmatch(r'#[0-9a-fA-F]{6}', value) else fallback


def static_caption_key(text, x, y, font_key, colors, outline, shadow, surface, scene, progress, scale, opacity):
    # Animated captions deliberately keep their existing per-frame path.
    if progress is not None or scale != 1.0 or opacity != 1.0:
        return None
    return (text, x, y, font_key, tuple(colors), outline, shadow, surface, tuple(scene))
