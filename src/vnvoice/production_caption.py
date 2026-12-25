"""Shared presentation policy; never mutate speech/translation cues."""
from dataclasses import replace, dataclass
from math import ceil
from functools import lru_cache
from .video_tools import Cue
from .caption_layout import wrap_caption


def validate_layout(layout):
    if not layout:
        return {}
    base = {'width_percent','max_lines','mode','punctuation'}
    extra = {'vertical_max_columns','vertical_rows','vertical_direction','vertical_gap'}
    fit = {'vertical_auto_fit', 'vertical_height_percent'}
    if not isinstance(layout, dict) or set(layout) not in (base, base | extra, base | extra | fit, base | extra | fit | {'vertical_unit'}, base | extra | fit | {'vertical_unit', 'vertical_align'}, base | extra | fit | {'vertical_unit', 'vertical_align', 'vertical_row_gap', 'vertical_break'}):
        raise ValueError('Cấu hình căn dòng không hợp lệ.')
    if (type(layout['width_percent']) is not int or not 35 <= layout['width_percent'] <= 100
        or type(layout['max_lines']) is not int or not 1 <= layout['max_lines'] <= 4
        or layout['mode'] not in ('smart','keep','one','balance2','balance3','vertical')
        or type(layout['punctuation']) is not bool):
        raise ValueError('Thông số căn dòng ngoài phạm vi.')
    if extra <= set(layout):
        if (layout['mode'] != 'vertical' or type(layout['vertical_max_columns']) is not int
            or not 1 <= layout['vertical_max_columns'] <= 3
            or type(layout['vertical_rows']) is not int or not 4 <= layout['vertical_rows'] <= 40
            or layout['vertical_direction'] not in ('rtl', 'ltr')
            or type(layout['vertical_gap']) is not int or not -50 <= layout['vertical_gap'] <= 100):
            raise ValueError('Thông số chữ dọc ngoài phạm vi.')
    if fit <= set(layout) and (type(layout['vertical_auto_fit']) is not bool
            or type(layout['vertical_height_percent']) is not int
            or not 30 <= layout['vertical_height_percent'] <= 100):
        raise ValueError('Thông số vừa khung chữ dọc ngoài phạm vi.')
    if layout.get('vertical_unit', 'character') not in ('auto', 'word', 'character'):
        raise ValueError('Đơn vị chữ dọc không hợp lệ.')
    if layout.get("vertical_align", "middle") not in ("top", "middle", "bottom"):
        raise ValueError("Căn cột không hợp lệ.")
    if type(layout.get("vertical_row_gap", 0)) is not int or not -70 <= layout.get("vertical_row_gap", 0) <= 100:
        raise ValueError("Khoảng cách hàng ngoài phạm vi.")
    if layout.get("vertical_break", "balanced") not in ("balanced", "punctuation"):
        raise ValueError("Ngắt cột không hợp lệ.")
    return dict(layout)


def qt_measure(style):
    from PySide6.QtGui import QFont, QFontMetricsF, QGuiApplication
    if QGuiApplication.instance() is None:
        raise RuntimeError('Căn dòng theo font cần phiên Qt đang chạy. Hãy tiếp tục hàng đợi từ VNVoice Studio.')
    font = QFont(style.get('font_name','Arial'))
    font.setPixelSize(style.get('font_size',54)); font.setBold(False)
    return QFontMetricsF(font).horizontalAdvance


def vertical_caption(text):
    """Stack upright characters, retaining Vietnamese combining accents.

    Whitespace separates words with a blank row. This is presentation only,
    not Unicode vertical typography or automatic multi-column layout.
    """
    import unicodedata
    units = []
    for char in text.replace('\r\n', '\n').replace('\r', '\n'):
        if char.isspace():
            if units and units[-1] != '\u00a0':
                units.append('\u00a0')
        elif units and units[-1] != '\u00a0' and (unicodedata.category(char).startswith('M') or char == '\u200d' or units[-1].endswith('\u200d')):
            units[-1] += char
        else:
            units.append(char)
    if units and units[-1] == '\u00a0':
        units.pop()
    return '\n'.join(units)


def vertical_units(text, unit='auto'):
    """Whitespace-delimited Latin words, upright CJK graphemes in auto mode.

    Vietnamese syllables/words stay intact; no linguistic compound inference.
    """
    import unicodedata
    if unit == 'character':
        return tuple(vertical_caption(text).split('\n')) if text.strip() else ()
    if unit == 'word':
        return tuple(text.split())
    result = []
    for word in text.split():
        latin = ''
        for glyph in vertical_caption(word).split('\n'):
            c = glyph[0]
            name = unicodedata.name(c, '')
            cjk = any(k in name for k in ('CJK', 'HIRAGANA', 'KATAKANA', 'HANGUL', 'IDEOGRAPH'))
            if cjk:
                if latin:
                    result.append(latin); latin = ''
                result.append(glyph)
            else:
                latin += glyph
        if latin:
            result.append(latin)
    return tuple(result)


def vertical_row_capacity(layout, style):
    size = max(16, min(120, int(style.get('font_size', 54))))
    return min(layout.get('vertical_rows', 12), max(1, int(960 / (size * ((1.5 if layout.get('vertical_row_gap', 0) < 0 else 1.3) + layout.get('vertical_row_gap', 0) / 100)))))


def vertical_columns(text, layout, style):
    """Physical left-to-right columns; overflow never truncates the source."""
    split = _vertical_columns if len(text) <= 4096 else _vertical_columns.__wrapped__
    return split(text, vertical_row_capacity(layout, style),
                             layout.get('vertical_max_columns', 1), layout.get('vertical_direction', 'rtl'), layout.get('vertical_unit', 'character'), layout.get('vertical_break', 'balanced'))


@lru_cache(maxsize=256)
def _vertical_columns(text, rows, max_columns, direction, unit='character', break_mode='balanced'):
    units = vertical_units(text, unit)
    if not units:
        return ()
    count = min(max_columns, ceil(len(units) / rows))
    q, r = divmod(len(units), count)
    columns = []
    start = 0
    for i in range(count):
        end = start + q + (i < r)
        if break_mode == 'punctuation' and i < count - 1:
            # Prefer a nearby sentence boundary, never drop units or create empty columns.
            candidates = range(max(start+1, end-2), min(len(units)-(count-i-1), end+2)+1)
            boundaries = [b for b in candidates if units[b-1].endswith(tuple(',.;:!?，。！？；：、'))]
            if boundaries:
                end = min(boundaries, key=lambda b: (abs(b-end), b))
            end = min(end, len(units)-(count-i-1))
        if i == count - 1:
            end = len(units)
        columns.append('\n'.join(units[start:end]))
        start = end
    return tuple(reversed(columns)) if direction == 'rtl' else tuple(columns)


def vertical_pitch(style, layout):
    size = max(16, min(120, int(style.get('font_size', 54))))
    # Include space for full-width glyphs and outlines; gap expressed in % em.
    return round(size * (1.35 + layout.get('vertical_gap', 20) / 100) + 2 * int(style.get('outline', 3)))


@dataclass(frozen=True)
class VerticalPlan:
    columns: tuple
    pitch: int
    font_size: int
    width: int
    height: int
    overflow: bool
    row_step: int = 0


def vertical_plan(text, layout, style):
    """Cache immutable geometry, excluding colors and unrelated style controls."""
    # Cap retained text size as well as number of cached entries.
    keys = ('font_size', 'outline', 'shadow', 'surface')
    geometry = tuple((k, style[k]) for k in keys if k in style)
    if len(text) > 4096:
        return _compute_vertical_plan(text, layout, dict(geometry))
    return _cached_vertical_plan(text, tuple(sorted(layout.items())), geometry)


@lru_cache(maxsize=256)
def _cached_vertical_plan(text, layout, geometry):
    return _compute_vertical_plan(text, dict(layout), dict(geometry))


def _compute_vertical_plan(text, layout, style):
    """Shared estimated fit on the ASS logical canvas; no text or position edits.

    Keep the original column split while shrinking, so fit cannot collapse
    three columns into one and make the result taller again.
    """
    from .caption_surface import surface_padding
    size = max(16, min(120, int(style.get('font_size', 54))))
    columns = vertical_columns(text, layout, style)
    if not columns:
        return VerticalPlan((), 0, size, 0, 0, False)
    rows = max(len(col.split('\n')) for col in columns)
    pad = surface_padding(style.get('surface', 'none'), style.get('outline', 3), style.get('shadow', 1))
    max_width = 1920 * layout.get('width_percent', 85) / 100
    max_height = 1080 * layout.get('vertical_height_percent', 88) / 100
    # Character count is independent of the candidate font size.
    longest = 0
    if layout.get('vertical_unit', 'character') != 'character':
        import unicodedata
        longest = max(sum(0.0 if unicodedata.category(ch).startswith('M') else
                              1.0 if unicodedata.east_asian_width(ch) in ('W', 'F') else
                              0.40 if ch in 'ilI.,:;!|’' else 0.95 if ch in 'MWmw' else 0.72
                              for ch in unicodedata.normalize('NFC', row))
                      for col in columns for row in col.split('\n'))
    gap = layout.get('vertical_gap', 20)
    # Negative gap is a percentage of the full column pitch rather than just
    # one em: long Vietnamese words otherwise barely move closer together.
    spacing_layout = dict(layout, vertical_gap=max(0, gap))
    while True:
        pitch = vertical_pitch(dict(style, font_size=size), spacing_layout)
        if longest:
            pitch = max(pitch, ceil(size * (longest + max(0, gap) / 100) + pad))
        if gap < 0:
            pitch = max(1, round(pitch * (1 + gap / 100)))
        width = ceil(pitch * len(columns) + pad)
        row_step = round(size * (1.5 + layout.get("vertical_row_gap", 0) / 100)) if layout.get("vertical_row_gap", 0) else 0
        height = ceil(rows * (row_step or size * 1.5) + pad)
        overflow = width > max_width or height > max_height
        if not overflow or not layout.get('vertical_auto_fit', False) or size == 16:
            return VerticalPlan(columns, pitch, size, width, height, overflow, row_step)
        size -= 1


@dataclass
class VerticalPresentationCue(Cue):
    columns: tuple = ()
    pitch: int = 0
    fitted_font_size: int = 0
    column_align: str = "middle"
    column_height: int = 0
    row_step: int = 0


def vertical_preview_html(columns, pitch, align="middle", row_step=0):
    from html import escape
    if row_step:
        cells = ''.join(f'<td width="{pitch}" align="center" valign="{align}">' + ''.join(f'<p style="margin:0; line-height:{row_step}px;">{escape(ch).replace(chr(160), "&nbsp;")}</p>' for ch in col.split('\n')) + '</td>' for col in columns)
        return '<table cellspacing="0" cellpadding="0" border="0"><tr>' + cells + '</tr></table>'
    cells = ''.join(f'<td width="{pitch}" align="center" valign="{align}">' +
                    '<br/>'.join(escape(ch).replace('\u00a0', '&nbsp;') for ch in col.split('\n')) + '</td>' for col in columns)
    return '<table cellspacing="0" cellpadding="0" border="0"><tr>' + cells + '</tr></table>'


def presentation_style(layout, style):
    result = dict(style or {})
    if layout.get('mode') == 'vertical':
        result['karaoke'] = False
    return result


def format_caption(text, layout, style, measure):
    if layout['mode'] == 'vertical':
        return '\n'.join(vertical_units(text, layout.get('vertical_unit', 'character')))
    from .caption_surface import surface_padding
    pad = surface_padding(style.get('surface','none'), style.get('outline',3), style.get('shadow',1)) if style.get('surface','none') != 'none' else 2 * style.get('outline',3) + 12
    width = 1920 * layout['width_percent'] / 100 - pad
    return wrap_caption(text, measure, width, layout['max_lines'], layout['mode'], layout['punctuation'])


def presentation_cues(cues, layout, style, measure=None):
    layout = validate_layout(layout)
    if not layout:
        return list(cues)
    if layout['mode'] == 'vertical':
        if 'vertical_max_columns' not in layout:
            return [replace(c, text=vertical_caption(c.text), karaoke=False) for c in cues]
        result = []
        for c in cues:
            plan = vertical_plan(c.text, layout, style)
            result.append(VerticalPresentationCue(c.start_ms, c.end_ms, c.text, c.x, c.y, False, c.speaker,
                                                  plan.columns, plan.pitch, plan.font_size if layout.get('vertical_auto_fit') else 0,
                                                  layout.get('vertical_align', 'middle'), plan.height, plan.row_step))
        return result
    if measure is None:
        measure = qt_measure(style)
    return [replace(c, text=format_caption(c.text, layout, style, measure)) for c in cues]
