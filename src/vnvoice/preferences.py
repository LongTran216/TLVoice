"""Persistent local user preferences with safe defaults and atomic writes."""
import json
from pathlib import Path
from .atomic_storage import write_json
from .config import DATA_DIR

SETTINGS_FILE = DATA_DIR / 'settings.json'
DEFAULTS = {
    'theme': 'dark', 'custom_theme': {}, 'font_color': '', 'wallpaper': '',
    'button_finish': 'gloss', 'button_strength': 65, 'button_radius': 7,
    'panel_opacity': 100, 'window_opacity': 100,
    'voice_dir': str(DATA_DIR / 'voices'),
    'export_dir': str(DATA_DIR / 'exports'),
    'audiobook_dir': str(DATA_DIR / 'audiobooks'),
    'chunk_size': 800, 'doc_preview_chars': 12000,
    # Legacy values retained for backward compatibility with existing projects.
    # Version 4.3 does not expose or use AI Character Director.
    'ai_provider': 'openai', 'ai_model_openai': 'gpt-4o-mini',
    'ai_model_gemini': 'gemini-2.5-flash', 'ai_endpoint': 'https://api.openai.com/v1/chat/completions',
}

def load_preferences(path=None):
    target = Path(path) if path is not None else SETTINGS_FILE
    values = DEFAULTS.copy()
    try:
        raw = json.loads(target.read_text(encoding='utf-8'))
        if isinstance(raw, dict):
            for key in values:
                if key in raw and isinstance(raw[key], type(values[key])):
                    values[key] = raw[key]
    except (FileNotFoundError, ValueError, OSError):
        pass
    from .studio_palette import THEME_NAMES, make_palette
    try:
        make_palette(values['custom_theme'])
    except ValueError:
        values['custom_theme'] = {}
    if values['theme'] not in THEME_NAMES or (values['theme']=='custom' and not values['custom_theme']):
        values['theme'] = 'dark'
    from .premium_visual import normalize_finish
    values['button_finish'] = normalize_finish(values['button_finish'])
    values['button_strength'] = max(0, min(100, values['button_strength']))
    values['button_radius'] = max(3, min(12, values['button_radius']))
    values['chunk_size'] = min(900, max(500, values['chunk_size']))
    for key in ('panel_opacity', 'window_opacity'):
        values[key] = max(35 if key == 'panel_opacity' else 55, min(100, values[key]))
    return values

def save_preferences(values, path=None):
    target = Path(path) if path is not None else SETTINGS_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = {key: values.get(key, default) for key, default in DEFAULTS.items()}
    return write_json(target, clean, indent=2, allow_nan=True, durable=True)

def folder_for(settings, kind):
    key = {'voices': 'voice_dir', 'exports': 'export_dir', 'audiobooks': 'audiobook_dir'}[kind]
    folder = Path(settings[key]).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_settings_background(values, *, migrate=False, cancel=None, progress=None):
    """Run file and SQLite I/O in TaskWorker; retain originals on migration."""
    if cancel is not None and cancel.is_set():
        raise InterruptedError('Đã dừng lưu cài đặt.')
    for kind in ('voices','exports','audiobooks'):
        folder_for(values,kind)
    if migrate:
        from .voice_storage import migrate_voice_library
        migrate_voice_library(values['voice_dir'], cancel=cancel, progress=progress, preferences=values)
    else:
        from .library_transaction import library_lock, recover_locked
        with library_lock():
            recover_locked()
            if cancel is not None and cancel.is_set():
                raise InterruptedError('Đã dừng lưu cài đặt.')
            save_preferences(values)
    return values
