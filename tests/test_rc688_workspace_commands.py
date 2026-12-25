from pathlib import Path
import ast
TEXT=(Path(__file__).resolve().parents[1]/"src/vnvoice/main.py").read_text(encoding="utf-8")

def test_new_groups():
    for group in ("btn, sync, tag, play","remove, remove_all","load, btn","*manage","*marks","refresh_models, install_model","*sherpa_commands","impact_button, duplicate_button, pip_info, pip_purge","move, undo, delete, close"):
        assert "_CompactCommandBar("+group+")" in TEXT

def test_routes_preserved():
    for route in ("refresh_voices","_sync_voice_library","tag_voice","play_selected_voice","do_batch","load_batch","_director_import_roles","_director_delete_character","_subtitle_region_delete","_download_selected_whisper","_install_sherpa"):
        assert "self."+route in TEXT
    assert "_remove_missing_voices(False)" in TEXT
    assert "_remove_missing_voices(True)" in TEXT
    ast.parse(TEXT)
