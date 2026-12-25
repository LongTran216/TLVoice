"""Shared theme colors for compact composer buttons, including menu controls."""
from .studio_palette import studio_palette, accent_text


def composer_style(theme, custom=None):
    p=studio_palette(theme,custom)
    ink=accent_text(p.accent)
    return f'''
QPushButton, QToolButton {{background: {p.secondary}; color: {p.text}; border: 1px solid {p.outline}; border-radius: 5px; padding: 2px 6px; min-height: 18px; min-width: 0px;}}
QPushButton:hover, QToolButton:hover {{background: {p.hover}; border-color: {p.focus};}}
QPushButton[composerPrimary="true"], QToolButton:checked {{background: {p.accent}; color: {ink}; border-color: {p.accent};}}
QPushButton[composerPrimary="true"]:hover, QToolButton:checked:hover {{background: {p.accent_hover}; color: {accent_text(p.accent_hover)};}}
QPushButton:disabled, QToolButton:disabled {{background: {p.disabled}; color: {p.muted}; border-color: {p.outline};}}
QPushButton:focus, QToolButton:focus {{border-color: {p.focus};}}
QToolButton::menu-indicator {{width: 0px; image: none;}}
'''
