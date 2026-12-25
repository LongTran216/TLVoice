"""Validated, serializable snapshot of the editor mastering controls."""
from pathlib import Path
from math import isfinite


def validate_mixer(options, dub):
    if options is None or options == {}:
        return {}
    if not isinstance(options, dict) or not dub:
        raise ValueError('Mixer Pro tự động cần bật lồng tiếng.')
    defaults = dict(music=None, original_volume=1., narration_volume=1., music_gain=.15,
                    duck=True, normalize=True, fade_in=0., fade_out=0.)
    if set(options) - defaults.keys():
        raise ValueError('Tùy chọn Mixer Pro không hợp lệ.')
    result = defaults | options
    for key in ('original_volume', 'narration_volume', 'music_gain', 'fade_in', 'fade_out'):
        value = result[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= (30 if key.startswith('fade') else 2):
            raise ValueError(f'Giá trị Mixer Pro không hợp lệ: {key}')
    for key in ('duck', 'normalize'):
        if type(result[key]) is not bool:
            raise ValueError(f'Tùy chọn Mixer Pro không hợp lệ: {key}')
    if result['music']:
        path = Path(result['music']).resolve(strict=True)
        if not path.is_file(): raise ValueError('Nhạc nền không hợp lệ.')
        result['music'] = str(path)
    else:
        result['music'] = None
    return result
