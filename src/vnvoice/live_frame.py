"""Geometry for the existing Qt video surface, without CPU frame copies."""
from .frame_preview_geometry import preview_geometry


def surface_rect(source, target, fit):
    """Return normalized full-video rectangle, clipped by the target canvas.

    Blur uses contain geometry for foreground; the live backdrop is rendered separately.
    """
    crop, dest = preview_geometry(source, target, fit)
    if fit in ('contain', 'blur'):
        return dest
    x,y,w,h = crop
    return -x/w,-y/h,1/w,1/h


def position_scale(target):
    """Font size multiplier in a scene with fixed logical width 1920."""
    return (1920*target[1]/target[0])/1080 if target[1]>target[0] else 1.


def apply_surface(item, clip, source, target, fit):
    from PySide6.QtCore import QSizeF, QPointF
    x,y,w,h=surface_rect(source,target,fit)
    width,height=1920.,1920.*target[1]/target[0]
    clip.setRect(0,0,width,height)
    item.setSize(QSizeF(w*width,h*height))
    item.setOffset(QPointF(0,0))
    item.setPos(x*width,y*height)
    return width,height
