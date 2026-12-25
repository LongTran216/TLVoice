"""Readable foreground colors for user-customizable themes."""
def _rgb(hex_color):
    h=hex_color.lstrip('#')
    if len(h)==3:h=''.join(c*2 for c in h)
    return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))

def _luminance(color):
    c=_rgb(color)
    linear=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in c]
    return sum(x*y for x,y in zip(linear,(.2126,.7152,.0722)))

def contrast_ratio(a,b):
    x,y=sorted((_luminance(a),_luminance(b)),reverse=True)
    return (x+.05)/(y+.05)

def readable_foreground(requested,background,fallback):
    try:
        return requested if contrast_ratio(requested,background)>=4.5 else fallback
    except (ValueError,IndexError):
        return fallback
