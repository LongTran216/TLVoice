"""One semantic palette for shell, workspace controls and native Qt palette."""
from dataclasses import dataclass
import json, re
from pathlib import Path
from .ui_contrast import contrast_ratio

@dataclass(frozen=True)
class StudioPalette:
    background: str
    surface: str
    field: str
    outline: str
    secondary: str
    hover: str
    text: str
    muted: str
    accent: str
    accent_hover: str
    accent_pressed: str
    focus: str
    disabled: str

PALETTES = {
    'dark': StudioPalette('#16171b','#202228','#191b20','#393c46','#2b2e37','#383b48','#ececf2','#b2b4c2','#514c88','#625b9b','#413d70','#aaa4df','#30323a'),
    'light': StudioPalette('#f0f0f4','#ffffff','#f8f8fa','#c7c8d1','#e8e8ef','#dedfe9','#282932','#555866','#514c88','#625b9b','#413d70','#625b9b','#e2e2e8'),
    'creative': StudioPalette('#171427','#241e37','#1c172c','#514363','#332b48','#443757','#f0e9ff','#c7b8dd','#684b9a','#7657ad','#503775','#c4a1ff','#393249'),
}

THEME_NAMES = {'dark':'Graphite (RC35)', 'light':'Minimal Light', 'creative':'Creative Studio',
    'obsidian_gold':'Obsidian Gold', 'midnight_sapphire':'Midnight Sapphire',
    'titanium_silver':'Titanium Silver', 'carbon_copper':'Carbon Copper',
    'deep_emerald':'Deep Emerald', 'nordic_frost':'Nordic Frost',
    'royal_amethyst':'Royal Amethyst', 'pearl_platinum':'Pearl Platinum', 'noir_champagne':'Noir Champagne',
    'ink_jade':'Ink Jade', 'velvet_bordeaux':'Velvet Bordeaux', 'ivory_mocha':'Ivory Mocha', 'custom':'Cá nhân'}

HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')
CUSTOM_FIELDS = ('background','surface','field','outline','secondary','text','muted','accent')

def mix(a,b,amount):
    return '#' + ''.join(f'{round(int(a[i:i+2],16)*(1-amount)+int(b[i:i+2],16)*amount):02x}' for i in (1,3,5))

def accent_text(color):
    return max(('#ffffff','#000000'), key=lambda fg:contrast_ratio(fg,color))

def safe_variant(color, target, amount):
    fg=accent_text(color)
    candidate=mix(color,target,amount)
    return candidate if contrast_ratio(fg,candidate)>=4.5 else color

def make_palette(values):
    if not isinstance(values,dict) or set(values)!=set(CUSTOM_FIELDS) or any(not isinstance(v,str) or not HEX.fullmatch(v) for v in values.values()):
        raise ValueError('Bảng màu phải đủ 8 mã màu #RRGGBB.')
    v={k:c.lower() for k,c in values.items()}
    for bg in ('background','surface','field','secondary'):
        if contrast_ratio(v['text'],v[bg])<4.5 or contrast_ratio(v['muted'],v[bg])<4.5:
            raise ValueError('Màu chữ / chữ phụ không đủ tương phản với '+bg+' (tối thiểu 4.5:1).')
    hover=mix(v['secondary'],v['text'],.06)
    if contrast_ratio(v['text'],hover)<4.5: hover=v['secondary']
    focus=v['accent'] if contrast_ratio(v['accent'],v['field'])>=3 else v['text']
    return StudioPalette(**v, hover=hover, accent_hover=safe_variant(v['accent'],'#ffffff',.08),
        accent_pressed=safe_variant(v['accent'],'#000000',.12), focus=focus, disabled=v['secondary'])

# Order matches the proposed themes; muted and accent variants are adjusted for contrast.
for key,colors in {
 'obsidian_gold':('#111113','#1c1c20','#151518','#34343b','#29292f','#f1eee8','#aaa7a2','#c4a574'),
 'midnight_sapphire':('#0c1220','#141d2d','#101827','#2d3c54','#202c40','#e9effa','#9baac0','#426db5'),
 'titanium_silver':('#151618','#202226','#181a1d','#3a3e45','#2c3036','#f0f2f5','#a4aab4','#bac2ce'),
 'carbon_copper':('#141313','#201e1d','#181716','#403832','#302b28','#f2e9e3','#b4a59c','#bc805e'),
 'deep_emerald':('#101715','#192420','#131c19','#34483e','#26372f','#e8f1eb','#a6bbae','#357a5f'),
 'nordic_frost':('#20262e','#2b333e','#242b34','#465464','#394553','#ecf1f7','#b9c6d3','#8cafc9'),
 'royal_amethyst':('#15121d','#211c2c','#191522','#443650','#322940','#f1ebf8','#b7a7ca','#7956ad'),
 'pearl_platinum':('#edeef1','#fafafc','#f1f2f5','#cdd1d9','#e2e5eb','#242b36','#535e6d','#46566e'),
 'noir_champagne':('#101012','#1b1a1b','#141315','#423b32','#2b2826','#f5efe5','#bdb1a1','#d6b98a'),
 'ink_jade':('#0e1519','#172328','#111c20','#34484c','#26383b','#e9f4ef','#adc5c0','#7fbca8'),
 'velvet_bordeaux':('#190f16','#261822','#1c121a','#4b3544','#392634','#f9edf2','#d1b5c2','#c58ca5'),
 'ivory_mocha':('#eee8df','#fffaf3','#f7f1e9','#c4b6a6','#e4d9cb','#332821','#65564b','#795846'),
}.items():
    PALETTES[key]=make_palette(dict(zip(CUSTOM_FIELDS,colors)))

def palette_values(p):
    return {key:getattr(p,key) for key in CUSTOM_FIELDS}

def studio_palette(theme, custom=None):
    if theme=='custom':
        try: return make_palette(custom)
        except ValueError: return PALETTES['dark']
    return PALETTES.get(theme, PALETTES['dark'])

def is_dark_palette(p):
    return contrast_ratio('#ffffff', p.background) > contrast_ratio('#000000', p.background)

def import_theme(path):
    with Path(path).open('rb') as f: data=f.read(65537)
    if len(data)>65536: raise ValueError('File bảng màu quá lớn.')
    obj=json.loads(data)
    if not isinstance(obj,dict) or obj.get('version')!=1: raise ValueError('Định dạng bảng màu không hợp lệ.')
    return palette_values(make_palette(obj.get('colors')))

def export_theme(path,p):
    Path(path).write_text(json.dumps({'version':1,'colors':palette_values(p)},indent=2),encoding='utf-8')

def progress_fill(p):
    # Text remains readable over both the trough and the filled portion.
    for i in range(11):
        c=mix(p.accent,p.secondary,i/10)
        if contrast_ratio(p.text,c)>=4.5: return c
    return p.secondary

def media_fill(color):
    for i in range(11):
        c=mix(color,'#000000',i/10)
        if contrast_ratio('#ffffff',c)>=4.5:return c
    return '#000000'


def shell_colors(theme, foreground=None, custom=None):
    p=studio_palette(theme, custom)
    t=foreground or p.text
    ink=accent_text(p.accent)
    return f'''
QWidget {{ color: {t}; }}
QMainWindow, QWidget#studioShell, QStackedWidget#studioPages {{ background: {p.background}; }}
QFrame#hero, QFrame#studioPlayerDock, QFrame#workflowRibbon, QListWidget#studioNav {{ background: {p.surface}; border: 1px solid {p.outline}; border-radius: 9px; }}
QLabel#brandTitle {{ color: {t}; font-size: 16pt; }}
QLabel#brandSubtitle {{ color: {p.muted}; }}
QFrame#hero {{ min-height: 0px; }}
QLabel#statePill {{ padding: 5px 10px; }}
QLabel#statePill {{ background: {p.secondary}; color: {t}; border: 1px solid {p.outline}; }}
QListWidget#studioNav::item {{ color: {t}; }}
QListWidget#studioNav::item:disabled {{ color: {p.muted}; background: transparent; }}
QListWidget#studioNav::item:selected {{ background: {p.accent}; color: {ink}; border: 1px solid {p.accent}; }}
QListWidget#studioNav::item:hover:!selected {{ background: {p.hover}; }}
QPushButton, QDialog QPushButton, QMessageBox QPushButton, QPushButton#workflowStep {{ background: {p.accent}; color: {ink}; border: 1px solid {p.accent}; border-radius: 7px; }}
QPushButton:hover, QDialog QPushButton:hover, QMessageBox QPushButton:hover, QPushButton#workflowStep:hover {{ background: {p.accent_hover}; border-color: {p.focus}; }}
QPushButton:pressed {{ background: {p.accent_pressed}; }}
QPushButton:disabled, QToolButton:disabled {{ background: {p.disabled}; color: {p.muted}; border-color: {p.outline}; }}
QPushButton[studioRole="secondary"], QToolButton[studioRole="secondary"], QPushButton#playerToggle {{ background: {p.secondary}; color: {t}; border: 1px solid {p.outline}; border-radius: 7px; }}
QPushButton[studioRole="secondary"]:hover, QToolButton[studioRole="secondary"]:hover {{ background: {p.hover}; }}
QPushButton[studioRole="secondary"]:disabled, QToolButton[studioRole="secondary"]:disabled {{ background: {p.disabled}; color: {p.muted}; }}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {p.focus}; }}
QLineEdit, QComboBox, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QListWidget, QTableWidget {{ background: {p.field}; color: {t}; border-color: {p.outline}; selection-background-color: {p.accent}; selection-color: {ink}; }}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {{ background: {p.disabled}; color: {p.muted}; border-color: {p.outline}; }}
QComboBox QAbstractItemView, QTableWidget QComboBox QAbstractItemView {{ background: {p.field}; color: {t}; selection-background-color: {p.accent}; selection-color: {ink}; }}
QTableWidget QComboBox {{ background: {p.field}; color: {t}; border-color: {p.outline}; }}
QTableWidget QHeaderView::section, QTableWidget::item:alternate {{ background: {p.surface}; color: {t}; }}
QTableWidget::item:selected, QTableWidget::item:selected:active {{ background: {p.accent}; color: {ink}; }}
QTabWidget::pane {{ background: {p.background}; border: 0; border-radius: 0; top: 0px; }}
QStackedWidget#studioPages, QScrollArea#pageScroller {{ border: 0; padding: 0; margin: 0; }}
QSplitter::handle {{ background: transparent; }}
QSplitter::handle:hover {{ background: {p.outline}; }}
QTabBar::tab {{ background: {p.secondary}; color: {t}; border-color: {p.outline}; }}
QTabBar::tab:selected {{ background: {p.accent}; color: {ink}; border-color: {p.accent}; }}
QTabBar::tab:hover:!selected {{ background: {p.hover}; color: {t}; }}
QGroupBox, QGroupBox::title {{ color: {t}; border-color: {p.outline}; }}
QProgressBar {{ background: {p.secondary}; color: {p.text}; border-color: {p.outline}; }}
QProgressBar::chunk {{ background: {progress_fill(p)}; }}
QSlider::groove:horizontal {{ background: {p.outline}; }}
QSlider::handle:horizontal {{ background: {p.focus}; }}
QScrollBar:vertical, QScrollBar:horizontal {{ background: {p.background}; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{ background: {p.outline}; border-radius: 5px; }}
QLabel, QCheckBox, QRadioButton {{ color: {t}; }}
QLabel[studioMuted="true"] {{ color: {p.muted}; }}
QLineEdit[readOnly="true"], QTextEdit[readOnly="true"], QPlainTextEdit[readOnly="true"] {{ color: {t}; }}
QTextEdit QAbstractScrollArea::viewport, QPlainTextEdit QAbstractScrollArea::viewport {{ background: {p.field}; }}
QCheckBox:disabled, QRadioButton:disabled {{ color: {p.muted}; }}
QCheckBox::indicator {{ background: {p.field}; border-color: {p.muted}; }}
QCheckBox::indicator:checked {{ background: {p.accent}; border: 3px solid {p.field}; }}
QStatusBar, QDialog, QMessageBox, QInputDialog, QFileDialog {{ background: {p.surface}; color: {t}; border-color: {p.outline}; }}
QMessageBox QLabel, QDialog QLabel {{ color: {t}; }}
QComboBox::drop-down, QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ background: {p.secondary}; border-color: {p.outline}; }}
QToolButton {{ background: {p.secondary}; color: {t}; border-color: {p.outline}; }}
QToolButton:hover {{ background: {p.hover}; }}
QToolButton:checked {{ background: {p.accent}; color: {ink}; }}
QPushButton#workflowStep[activeStep="true"] {{ background: {p.accent}; color: {ink}; border-color: {p.focus}; }}
QMenu {{ background: {p.surface}; color: {t}; border: 1px solid {p.outline}; }}
QMenu::item:selected {{ background: {p.accent}; color: {ink}; }}
QToolButton#videoEditCommands {{ border: 1px solid {p.outline}; border-radius: 6px; padding: 4px 18px 4px 10px; font-weight: 600; }}
QMenu#videoEditMenu {{ padding: 4px; border-radius: 6px; }}
QMenu#videoEditMenu::item {{ padding: 6px 26px 6px 12px; border-radius: 4px; }}
QMenu#videoEditMenu::separator {{ height: 1px; background: {p.outline}; margin: 4px 6px; }}
QMenu#videoEditMenu::item:selected {{ background: {p.accent}; color: {ink}; }}
QMenu#videoEditMenu::item:disabled {{ color: {p.muted}; }}
QRadioButton::indicator {{ background: {p.field}; border: 1px solid {p.muted}; border-radius: 8px; }}
QRadioButton::indicator:checked {{ background: {p.accent}; border: 3px solid {p.field}; }}
QCheckBox::indicator:disabled {{ background: {p.disabled}; border-color: {p.outline}; }}
QCheckBox:focus, QRadioButton:focus {{ border-color: {p.focus}; }}
QToolTip {{ background: {p.surface}; color: {t}; border: 1px solid {p.outline}; }}
'''


def preview_transport_style(theme, custom=None, *, fullscreen=False):
    p = studio_palette(theme, custom)
    # Neutral transport, with a translucent scrim only in fullscreen.
    background = 'rgba(0, 0, 0, 105)' if fullscreen else '#20252c'
    return f"""
QWidget#videoFloatingControls {{ background: {background}; border: none; border-radius: 10px; }}
QToolButton {{ color: #ffffff; background: transparent; border: 1px solid transparent; border-radius: 6px; min-width: 0px; min-height: 0px; padding: 0px; }}
QToolButton:hover, QToolButton:focus {{ background: rgba(255,255,255,35); border-color: rgba(255,255,255,60); }}
QToolButton:checked {{ border-bottom: 2px solid {p.accent}; }}
QToolButton::menu-indicator {{ image: none; width: 0px; }}
QLabel {{ color: #f0f2f5; background: transparent; }}
QSlider {{ background: transparent; min-height: 15px; }}
QSlider::groove:horizontal {{ height: 5px; background: rgba(190,197,209,95); border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: #d5d9df; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #f1f3f5; width: 10px; height: 10px; margin: -3px 0; border-radius: 5px; }}
"""
