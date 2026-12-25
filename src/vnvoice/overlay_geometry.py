"""Convert scene positions to persistent normalized subtitle coordinates."""
from math import isfinite


def normalized_position(x, y, scene_height):
    if not all(isfinite(v) for v in (x, y, scene_height)) or scene_height <= 0:
        raise ValueError('Invalid video scene geometry')
    return round(max(0, min(1920, x))), round(max(0, min(1080, y * 1080 / scene_height)))


def bounded_origin(value, scene_start, scene_size, item_start, item_size):
    """Clamp a translated item; center oversized items instead of pinning an edge."""
    low = scene_start - item_start
    high = scene_start + scene_size - item_start - item_size
    if low > high:
        return (low + high) / 2
    return max(low, min(high, value))


def safe_caption_position(x, y, width, height, scene_height, margin=6):
    """Explicitly constrain an existing normalized center, preserving it if safe.

    Width and height are measured scene pixels including effect padding.
    Oversized text is centered, not silently resized. Reserve motion scale headroom.
    """
    if not all(isfinite(v) for v in (x,y,width,height,scene_height,margin)) or min(width,height)<0 or scene_height<=0 or not 0<=margin<=20:
        raise ValueError('Invalid safe caption geometry')
    from math import ceil, floor
    def axis(value, size, extent, normalized_extent):
        edge = extent * margin / 100 + size * .56
        low = ceil(edge * normalized_extent / extent)
        high = floor((extent-edge) * normalized_extent / extent)
        if low > high:
            return normalized_extent // 2
        return max(low,min(high,round(value)))
    return axis(x,width,1920,1920), axis(y,height,scene_height,1080)


def snap_caption_origin(value, scene_start, scene_size, item_start, item_size, margin=6, tolerance=10):
    """Snap translated item to safe edges or center, then enforce frame bounds.

    Tolerance is in scene units; callers convert from viewport pixels.
    """
    if not all(isfinite(v) for v in (value,scene_start,scene_size,item_start,item_size,margin,tolerance)) or scene_size<=0 or item_size<0 or not 0<=margin<=20 or tolerance<0:
        raise ValueError('Invalid snapping geometry')
    edge=scene_size*margin/100
    targets=[scene_start+(scene_size-item_size)/2-item_start]
    if item_size<=scene_size-2*edge:
        targets.extend([scene_start+edge-item_start,scene_start+scene_size-edge-item_start-item_size])
    nearest=min(targets,key=lambda t:abs(t-value))
    return bounded_origin(nearest if abs(nearest-value)<=tolerance else value,scene_start,scene_size,item_start,item_size)


def snap_region_origin(value, scene_start, scene_size, item_start, item_size, low, high, tolerance):
    """Snap to asymmetric normalized guide edges and center, not invisible margins."""
    if not all(isfinite(v) for v in (value,scene_start,scene_size,item_start,item_size,low,high,tolerance)) or scene_size<=0 or item_size<0 or not 0<=low<high<=1 or tolerance<0:
        raise ValueError('Invalid guide region')
    a,b=scene_start+scene_size*low,scene_start+scene_size*high
    targets=[(a+b-item_size)/2-item_start]
    if item_size<=b-a:
        targets.extend([a-item_start,b-item_start-item_size])
    nearest=min(targets,key=lambda t:abs(t-value))
    return bounded_origin(nearest if abs(nearest-value)<=tolerance else value,scene_start,scene_size,item_start,item_size)
