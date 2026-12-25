"""Bounded single-event ASS surfaces; no duplicate dialogue or AI dependency."""
SURFACES = {
    'none': ('Mặc định', 'Giữ viền và bóng hiện tại.'),
    'neon': ('Neon Glow', 'Viền màu và ánh sáng mềm.'),
    'depth': ('3D Depth', 'Bóng màu có hướng, tạo chiều sâu.'),
    'halo': ('Cinema Halo', 'Quầng sáng mềm quanh chữ.'),
    'ink': ('Ink Contrast', 'Viền đậm và bóng gọn cho cảnh sáng.'),
}

def surface_spec(mode, outline, shadow):
    if mode not in SURFACES: raise ValueError('Bề mặt chữ không hợp lệ')
    if mode == 'none': return outline, shadow, 0, False
    if mode == 'neon': return max(2,outline), max(3,shadow), 2.0, True
    if mode == 'depth': return max(1,outline), max(6,shadow), 0, True
    if mode == 'halo': return max(3,outline), max(4,shadow), 1.2, True
    return max(5,outline), max(2,shadow), 0, False

def ass_surface(mode, outline, shadow, accent):
    import re
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',accent): raise ValueError('Màu hiệu ứng không hợp lệ')
    border,depth,blur,colored=surface_spec(mode,outline,shadow)
    if mode=='none': return ''
    bgr=accent[5:7]+accent[3:5]+accent[1:3]
    out=rf'\bord{border}\shad{depth}'
    if colored: out+=rf'\4c&H{bgr}&\4a&H30&'
    if mode=='neon': out+=rf'\3c&H{bgr}&\xshad0\yshad0'
    if blur: out+=rf'\blur{blur}'
    if mode=='depth': out+=rf'\xshad{depth}\yshad{depth}'
    return out

def surface_padding(mode, outline, shadow):
    border,depth,blur,_=surface_spec(mode,outline,shadow)
    return 12+2*(border+depth+int(blur*3))
