"""Shared display-aspect-preserving output framing."""
PORTRAIT_FRAMES=((720,1280),(1080,1920))

FRAME_FIT_CHOICES = (
    ('Giữ toàn hình · viền đen', 'contain'),
    ('Lấp đầy · cắt giữa', 'cover'),
    ('Lấp đầy · ưu tiên trái/trên', 'cover_start'),
    ('Lấp đầy · ưu tiên phải/dưới', 'cover_end'),
    ('Giữ toàn hình · nền mờ', 'blur'),
) + tuple((f'Lấp đầy · vị trí {n}%', f'cover_{n}') for n in range(10,100,10) if n != 50)
FRAME_FITS = tuple(value for _, value in FRAME_FIT_CHOICES)

def crop_anchor(fit):
    """One framing policy for FFmpeg and both preview surfaces."""
    if fit not in FRAME_FITS or fit in ('contain', 'blur'):
        raise ValueError('Vị trí cắt không hợp lệ')
    if fit in ('cover_start', 'cover', 'cover_end'):
        return {'cover_start': 0., 'cover': .5, 'cover_end': 1.}[fit]
    return int(fit.split('_')[1])/100


def frame_filter(w,h,fit='contain'):
    if not isinstance(w,int) or not isinstance(h,int) or min(w,h)<2 or w%2 or h%2 or fit not in FRAME_FITS:
        raise ValueError('Khung hình không hợp lệ')
    # Respect display aspect ratio, including non-square pixels. Crop before
    # scaling in cover mode to avoid enormous intermediate frames.
    if fit=='blur':
        # Blur only a small background frame; foreground retains its display aspect.
        bw,bh=max(2,w//8//2*2),max(2,h//8//2*2)
        bg=frame_filter(bw,bh,'cover')
        radius=min(4,bw//4,bh//4)
        fg=f"scale=w='max(2,trunc(min({w},{h}*dar)/2)*2)':h='max(2,trunc(min({h},{w}/dar)/2)*2)',setsar=1"
        return f"split[bg][fg];[bg]{bg},boxblur={radius}:2,scale={w}:{h}[back];[fg]{fg}[front];[back][front]overlay=(W-w)/2:(H-h)/2,setsar=1"
    if fit=='contain':
        vf=f"scale=w='max(2,trunc(min({w},{h}*dar)/2)*2)':h='max(2,trunc(min({h},{w}/dar)/2)*2)',setsar=1,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
    else:
        anchor = f'{crop_anchor(fit):.2f}'
        vf=f"crop=w='max(2,trunc(min(iw,ih*{w}/{h}/if(gt(sar,0),sar,1))/2)*2)':h='max(2,trunc(min(ih,iw*if(gt(sar,0),sar,1)*{h}/{w})/2)*2)':x='(iw-ow)*{anchor}':y='(ih-oh)*{anchor}',scale={w}:{h},setsar=1"
    return vf

def portrait_filter(frame,fit="contain"):
    if frame is None: return None
    if tuple(frame) not in PORTRAIT_FRAMES: raise ValueError("Khung dọc không hợp lệ")
    return frame_filter(*frame,fit)
