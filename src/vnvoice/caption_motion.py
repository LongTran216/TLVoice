"""Bounded CPU-friendly caption motion and normalized safe-area anchors."""
from math import isfinite

def ass_cue_bounds(start_ms, end_ms):
    """ASS uses centiseconds: round inward without extending the source cue."""
    return ((start_ms + 9) // 10 * 10, end_ms // 10 * 10)

def ass_cue_duration(start_ms, end_ms):
    start, end = ass_cue_bounds(start_ms, end_ms)
    return max(0, end-start)


# Fractions of a bounded entrance/exit window, scale percent, opacity percent.
MOTIONS = {
    'none': ('Không hiệu ứng', ()),
    'rise': ('Rise Reveal', ((0,96,20),(.6,100,100),(1,100,100))),
    'drift': ('Side Glide', ((0,100,25),(.7,100,100),(1,100,100))),
    'spring': ('Spring Pop', ((0,78,30),(.45,110,100),(.72,97,100),(1,100,100))),
    'impact': ('Impact Zoom', ((0,112,10),(.35,94,100),(.7,103,100),(1,100,100))),
    'cinema': ('Cinema Reveal', ((0,91,0),(.65,100,100),(1,100,100))),
    'pulse': ('Rhythm Pulse', ((0,100,100),(.3,108,100),(.65,96,100),(1,100,100))),
    'settle': ('Soft Bounce', ((0,85,0),(.4,106,100),(.8,99,100),(1,100,100))),
}
ANCHORS = {'manual':('Tự do',0,0), 'bottom':('Dưới giữa',0,1), 'top':('Trên giữa',0,-1), 'center':('Chính giữa',0,0), 'left_top':('Trên trái',-1,-1), 'right_top':('Trên phải',1,-1), 'left_middle':('Giữa trái',-1,0), 'right_middle':('Giữa phải',1,0), 'left_bottom':('Dưới trái',-1,1), 'right_bottom':('Dưới phải',1,1), 'social':('Video dọc · tránh mép dưới',0,2)}

# Vertical-only placement presets; each cue retains its own horizontal coordinate.
VERTICAL_POSITIONS = {
    'vertical_top': ('Căn Y · trên', 0.0),
    'vertical_upper': ('Căn Y · 1/4', 0.25),
    'vertical_center': ('Căn Y · giữa', 0.5),
    'vertical_lower': ('Căn Y · 3/4', 0.75),
    'vertical_bottom': ('Căn Y · dưới', 1.0),
    'vertical_custom': ('Căn Y · Y tùy chỉnh', None),
}


def vertical_position(mode, x, y, height, scene_height=1080, margin=6):
    """Keep each cue's X; choose Y along the safe vertical interval."""
    from .overlay_geometry import safe_caption_position
    if mode not in VERTICAL_POSITIONS or not all(isfinite(v) for v in (x,y,height,scene_height,margin)) or not 0 <= x <= 1920 or not 0 <= y <= 1080:
        raise ValueError('Vị trí hàng dọc không hợp lệ')
    fraction = VERTICAL_POSITIONS[mode][1]
    _, top = safe_caption_position(x,0,0,height,scene_height,margin)
    _, bottom = safe_caption_position(x,1080,0,height,scene_height,margin)
    target = round(top+(bottom-top)*fraction) if fraction is not None else max(top,min(bottom,round(y)))
    return round(x), target


def keyframes(mode, duration, strength=100):
    if mode not in MOTIONS or type(strength) is not int or not 0 <= strength <= 100:
        raise ValueError('Hiệu ứng phụ đề không hợp lệ')
    if mode == 'none' or duration < 300 or strength == 0: return [(0,100,100)]
    window = min(420, int(duration*.34))
    frames = [(round(f*window),round(100+(s-100)*strength/100),round(100+(a-100)*strength/100)) for f,s,a in MOTIONS[mode][1]]
    if mode == "cinema" and duration >= 1000:
        exit_window = min(220, duration//5)
        frames.extend([(duration-exit_window,100,100),(duration,round(100-4*strength/100),100-strength)])
    elif mode == "pulse" and duration >= 1500:
        mid = duration//2
        frames.extend([(mid,100,100),(mid+100,round(100+6*strength/100),100),(mid+240,100,100)])
    return frames

def motion_at(mode,duration,elapsed,strength=100):
    frames=keyframes(mode,duration,strength)
    for (a,s,o),(b,t,p) in zip(frames,frames[1:]):
        if elapsed <= b:
            f=max(0,min(1,(elapsed-a)/max(1,b-a)))
            return (s+(t-s)*f)/100,(o+(p-o)*f)/100
    return frames[-1][1]/100,frames[-1][2]/100

def ass_motion(mode,duration,strength=100, *, shadow_alpha=128):
    frames=keyframes(mode,duration,strength)
    if len(frames)==1: return ''
    def tags(s,o):
        alpha=round(255*(100-o)/100)
        back=round(255-(255-shadow_alpha)*o/100)
        return rf'\fscx{s}\fscy{s}\alpha&H{alpha:02X}&\4a&H{back:02X}&'
    out=tags(*frames[0][1:])
    for a,b in zip(frames,frames[1:]):
        out+=rf'\t({a[0]},{b[0]},1,{tags(*b[1:])})'
    return out

def anchor_position(mode,width,height,scene_height=1080,margin=6):
    """width/height in scene pixels, result in existing ASS normalized coords.

    Reserve 12% motion headroom; if text cannot fit, center it on that axis.
    Social preset reserves 22% of the lower edge, not face tracking.
    """
    if mode not in ANCHORS or mode=='manual' or not all(isfinite(v) for v in (width,height,scene_height,margin)) or min(width,height)<0 or scene_height<=0 or not 0<=margin<=20:
        raise ValueError('Vị trí neo không hợp lệ')
    _,dx,dy=ANCHORS[mode]
    mx=1920*margin/100; my=scene_height*margin/100
    hx=width*.56; hy=height*.56
    left,right=mx+hx,1920-mx-hx
    top,bottom=my+hy,scene_height-my-hy
    x=960 if left>right or dx==0 else left if dx<0 else right
    y=scene_height/2 if top>bottom or dy==0 else top if dy<0 else bottom
    if dy==2 and top<=bottom: y=max(top,min(bottom,scene_height*.78-hy))
    return round(x),round(y*1080/scene_height)


def position_keyframes(mode, duration, x, y, strength=100):
    """Two bounded position keys in ASS coordinates; destination is editable anchor."""
    frames = keyframes(mode, duration, strength)
    if mode not in ('rise', 'drift') or len(frames) == 1:
        return ((0, x, y),)
    # Bound the origin to the normalized frame; destination stays unchanged.
    if mode == 'rise':
        delta = min(round(48 * strength / 100), max(0, 1080-y))
        start = (x, y+delta)
    else:
        delta = min(round(80 * strength / 100), max(0, x))
        start = (x-delta, y)
    if start == (x, y):
        return ((0, x, y),)
    return ((0, *start), (frames[-1][0], x, y))


def position_at(mode, duration, elapsed, x, y, strength=100):
    keys = position_keyframes(mode, duration, x, y, strength)
    if len(keys) == 1:
        return x, y
    (a, sx, sy), (b, ex, ey) = keys
    f = max(0, min(1, (elapsed-a)/max(1,b-a)))
    return sx+(ex-sx)*f, sy+(ey-sy)*f


def ass_position(mode, duration, x, y, strength=100):
    keys = position_keyframes(mode, duration, x, y, strength)
    if len(keys) == 1:
        return rf'\pos({x},{y})'
    (a,sx,sy),(b,ex,ey) = keys
    return rf'\move({sx},{sy},{ex},{ey},{a},{b})'
