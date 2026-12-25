"""Normalized geometry for an on-demand decoded-frame composition preview."""
import math
from functools import lru_cache
from .output_frame import FRAME_FITS, crop_anchor
from .portrait_caption import safe_bounds


def preview_geometry(source, target, fit):
    sw, sh = source; tw, th = target
    if min(sw, sh, tw, th) <= 0 or fit not in FRAME_FITS:
        raise ValueError('Khung hình không hợp lệ')
    a, b = sw / sh, tw / th
    if fit in ('contain', 'blur'):
        w, h = min(1., a/b), min(1., b/a)
        return (0., 0., 1., 1.), ((1-w)/2, (1-h)/2, w, h)
    anchor = crop_anchor(fit)
    w, h = min(1., b/a), min(1., a/b)
    return ((1-w)*anchor, (1-h)*anchor, w, h), (0., 0., 1., 1.)


def caption_guide(preset="social"):
    left,right,top,bottom = safe_bounds(preset)
    return left/608, top/1080, (right-left)/608, (bottom-top)/1080


def project_caption_position(x, y, target, text='', style=None, duration=2000, safe=True):
    """Project stored 1920x1080 cue coordinates into the export canvas."""
    style = style or {}
    if safe and target[1] > target[0]:
        # Only geometry-affecting style values belong in this bounded cache.
        keys = ('font_size', 'outline', 'shadow', 'motion', 'motion_strength',
                'surface', 'portrait_safe_preset', 'portrait_auto_fit')
        geometry = tuple((k, style[k]) for k in keys if k in style)
        project = _project_portrait if len(text) <= 4096 else _project_portrait.__wrapped__
        return project(x, y, text, geometry, duration)
    return x/1920, y/1080



@lru_cache(maxsize=256)
def _project_portrait(x, y, text, geometry, duration):
    from .portrait_caption import safe_horizontal_caption, portrait_fit
    style = dict(geometry)
    text, size, _ = portrait_fit(text, style, duration)
    x, y = safe_horizontal_caption(text, round(x*608/1920), y,
        size, style.get('outline',3), style.get('shadow',1),
        style.get('motion','none'), style.get('motion_strength',100), duration,
        style.get('surface','none'), style.get('portrait_safe_preset','social'))
    return x/608, y/1080

def stored_caption_position(nx, ny):
    return round(max(0,min(1,nx))*1920), round(max(0,min(1,ny))*1080)


def caption_scope_rows(current, selected, count, scope):
    """Resolve a scope against the captured table, without including hidden stale indices."""
    if scope == 'current': candidates = [current]
    elif scope == 'selected': candidates = selected
    elif scope == 'all': candidates = range(count)
    else: raise ValueError('Phạm vi phụ đề không hợp lệ')
    return tuple(sorted({i for i in candidates if 0 <= i < count}))


def preview_target(value, source):
    """None means keep original dimensions, not an implicit portrait conversion."""
    dims = tuple(source if value is None else value)
    if len(dims) != 2 or min(dims) <= 0: raise ValueError('Khung hình không hợp lệ')
    return dims


def resized_caption_font(start_size, delta_y, frame_height):
    """Relative handle drag in the shared 1080-unit caption space."""
    if frame_height <= 0: raise ValueError('Invalid frame height')
    return max(16,min(120,round(start_size+delta_y*1080/frame_height)))


def caption_preview_scale(frame_width, frame_height, *, portrait_output=False):
    """Qt live scene has width 1920; portrait output uses height 1080 units."""
    if frame_width <= 0 or frame_height <= 0:
        raise ValueError('Invalid preview dimensions')
    return frame_height/1080 if portrait_output else frame_width/1920


def next_portrait_frame(current, remembered=None):
    """Toggle source view without losing the chosen portrait resolution."""
    from .output_frame import PORTRAIT_FRAMES
    if current is not None:
        return None
    return tuple(remembered) if isinstance(remembered, (tuple, list)) and tuple(remembered) in PORTRAIT_FRAMES else PORTRAIT_FRAMES[0]


def decoded_display_size(image, video_item=None):
    """Use the same native display geometry as the live Qt surface.

    Pixel coordinates still refer to the decoded image; only the aspect ratio
    is taken from the active video output. Fall back when metadata is absent.
    """
    fallback = (image.width(), image.height())
    if video_item is not None:
        try:
            size = video_item.nativeSize()
            w, h = float(size.width()), float(size.height())
            if math.isfinite(w) and math.isfinite(h) and w > 0 and h > 0:
                return w, h
        except (AttributeError, TypeError, ValueError, RuntimeError, OverflowError):
            pass
    return fallback


def blur_thumbnail_size(target, max_edge=24):
    """Bound the approximate background's pixel count, preserving canvas aspect."""
    w, h = target
    if not (math.isfinite(w) and math.isfinite(h) and min(w,h)>0):
        raise ValueError('Khung hình không hợp lệ')
    scale = max_edge/max(w,h)
    return max(1,round(w*scale)), max(1,round(h*scale))
