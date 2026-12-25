"""Conservative social-video caption placement in 608 x 1080 ASS units.

For ordinary horizontal captions only. Font metrics are estimates; libass
performs actual word wrapping. The reserved region is a generic layout, not
an assertion about any particular platform's current overlay geometry.
"""
from math import ceil
import re
from functools import lru_cache
import unicodedata
from .caption_motion import keyframes

LEFT, RIGHT, TOP, BOTTOM = 36, 516, 108, 842
SAFE_PRESETS = {'social': (LEFT, RIGHT, TOP, BOTTOM), 'balanced': (36, 572, 65, 1015), 'wide': (18, 590, 32, 1048)}


def safe_bounds(preset='social'):
    if preset not in SAFE_PRESETS:
        raise ValueError('Vùng an toàn không hợp lệ')
    return SAFE_PRESETS[preset]



def _units(text):
    return sum(0 if unicodedata.combining(c) else 1 if unicodedata.east_asian_width(c) in ('W','F') else .7 for c in text)


def _limits(font_size, outline, shadow, motion, strength, duration, surface, preset="social"):
    left, right, _, _ = safe_bounds(preset)
    from .caption_surface import surface_spec
    border, depth, blur, _ = surface_spec(surface, outline, shadow)
    scale = max(s for _, s, _ in keyframes(motion, duration, strength)) / 100
    edge = ceil((border + depth + 4 + blur * 3) * scale)
    active = len(keyframes(motion, duration, strength)) > 1
    drift = round(80 * strength / 100) if active and motion == 'drift' else 0
    rise = round(48 * strength / 100) if active and motion == 'rise' else 0
    return scale, edge, drift, rise, max(1, right - left - drift - 2 * edge)


@lru_cache(maxsize=256)
def _wrap(text, font_size, outline, shadow, motion, strength, duration, surface, preset="social"):
    scale, _, _, _, width = _limits(font_size, outline, shadow, motion, strength, duration, surface, preset)
    capacity = width / max(1, font_size * scale)
    result = []
    for line in text.split('\n'):
        # Only replace whitespace at a wrap boundary; never split a karaoke token.
        parts = re.findall(r'\S+|[^\S\n]+', line)
        current = pending = ''
        units = 0.
        for part in parts:
            if part.isspace():
                pending += part
                continue
            extra = _units(pending) + _units(part)
            if current.strip() and units + extra > capacity:
                result.append(current)
                current, units, pending = '', 0., ''
                extra = _units(part)
            current += pending + part
            units += extra
            pending = ''
        result.append(current + pending)
    return '\n'.join(result)


def portrait_wrap(text, style=None, duration=2000):
    """Presentation-only shared line breaks; oversized unbroken tokens retained."""
    style = style or {}
    fn = _wrap if len(text) <= 4096 else _wrap.__wrapped__
    return fn(text, style.get('font_size',54), style.get('outline',3), style.get('shadow',1),
              style.get('motion','none'), style.get('motion_strength',100), duration, style.get('surface','none'), style.get('portrait_safe_preset','social'))


def safe_horizontal_caption(text, x, y, font_size, outline, shadow, motion, strength, duration, surface='none', preset='social'):
    scale, edge, drift, rise, width = _limits(font_size, outline, shadow, motion, strength, duration, surface, preset)
    left, right, top, bottom = safe_bounds(preset)
    units = [_units(line) for line in text.split('\n')]
    lines = sum(max(1, ceil(u * font_size * scale / width)) for u in units)
    half_height = ceil(lines * font_size * scale * .75) + edge
    low, high = top + half_height, bottom - half_height - rise
    y = max(low, min(high, y)) if low <= high else round((top + bottom - rise)/2)
    half_width = min(width/2, max(units, default=0)*font_size*scale/2) + edge
    lo, hi = ceil(left+drift+half_width), int(right-half_width)
    x = max(lo, min(hi, x)) if lo <= hi else round((left+drift+right)/2)
    return x, y


@lru_cache(maxsize=256)
def _fit(text, size, outline, shadow, motion, strength, duration, surface, preset="social", auto_fit=True):
    # Search largest fitting size. Explicit breaks and karaoke tokens survive.
    _, _, top, bottom = safe_bounds(preset)
    for candidate in (range(size, 15, -1) if auto_fit else (size,)):
        wrapped = _wrap.__wrapped__(text, candidate, outline, shadow, motion, strength, duration, surface, preset)
        scale, edge, drift, rise, width = _limits(candidate, outline, shadow, motion, strength, duration, surface, preset)
        fits = (max((_units(line) for line in wrapped.split('\n')), default=0)*candidate*scale <= width
                and 2*(ceil(len(wrapped.split('\n'))*candidate*scale*.75)+edge)+rise <= bottom-top)
        if fits or candidate == 16 or not auto_fit:
            return wrapped, candidate, not fits


def portrait_fit(text, style=None, duration=2000):
    """Return presentation text, effective font size and estimated overflow."""
    style = style or {}
    size = max(16, min(120, int(style.get('font_size',54))))
    fn = _fit if len(text)<=4096 else _fit.__wrapped__
    return fn(text, size, style.get('outline',3), style.get('shadow',1),
              style.get('motion','none'), style.get('motion_strength',100), duration, style.get('surface','none'), style.get('portrait_safe_preset','social'), style.get('portrait_auto_fit',True))
