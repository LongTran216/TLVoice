"""Portable, validated typography presets; never store cue data or positions."""
import json
import re
from pathlib import Path
from .atomic_storage import write_json
from .production_caption import validate_layout
from .caption_motion import MOTIONS
from .caption_surface import SURFACES


def validate_preset(data):
    if not isinstance(data, dict) or set(data) != {'schema', 'style', 'layout'} or type(data['schema']) is not int or data['schema'] != 1:
        raise ValueError('Mẫu thiết kế không hợp lệ.')
    style = data['style']
    ranges = {'font_size': (16, 120), 'outline': (0, 10), 'shadow': (0, 10), 'motion_strength': (0, 100)}
    colors = ('color', 'outline_color', 'highlight_color', 'surface_color')
    choices = {'motion': MOTIONS, 'surface': SURFACES, 'karaoke_effect': ('step', 'sweep')}
    if not isinstance(style, dict) or set(style) != set(ranges) | set(colors) | set(choices) | {'font_name', 'karaoke'}:
        raise ValueError('Thiếu hoặc thừa thông số kiểu chữ.')
    for key, (lo, hi) in ranges.items():
        if type(style[key]) is not int or not lo <= style[key] <= hi:
            raise ValueError(f'Thông số ngoài phạm vi: {key}')
    for key in colors:
        if not isinstance(style[key], str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', style[key]):
            raise ValueError(f'Màu không hợp lệ: {key}')
    for key, values in choices.items():
        if not isinstance(style[key], str) or style[key] not in values:
            raise ValueError(f'Hiệu ứng không hợp lệ: {key}')
    font = style['font_name']
    if not isinstance(font, str) or not font.strip() or len(font)>200 or any(c in font for c in ',\r\n\x00') or type(style['karaoke']) is not bool:
        raise ValueError('Font hoặc karaoke không hợp lệ.')
    layout = validate_layout(data['layout'])
    if not layout:
        raise ValueError('Thiếu bố cục chữ.')
    return {'schema': 1, 'style': dict(style), 'layout': layout}


def load_preset(path):
    with Path(path).open('rb') as f:
        raw = f.read(65537)
    if len(raw)>65536:
        raise ValueError('Mẫu thiết kế quá lớn.')
    return validate_preset(json.loads(raw.decode('utf-8-sig')))


def save_preset(path, data):
    data = validate_preset(data)
    path = Path(path)
    return write_json(path, data, indent=2, allow_nan=True)
