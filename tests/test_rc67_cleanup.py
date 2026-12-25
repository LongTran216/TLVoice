from pathlib import Path
import pytest
from vnvoice.autonomous import Production, run_production
from vnvoice.batch_settings import validate_options
ROOT=Path(__file__).resolve().parents[1]

def test_removed_legacy_translation_runtime_and_installers():
    for name in ('INSTALL_TRANSLATION.bat','scripts/install_translation.py','src/vnvoice/translation_setup.py','src/vnvoice/portable_llama.py'):
        assert not (ROOT/name).exists()
    for name in ('src/vnvoice/main.py','src/vnvoice/autonomous.py','scripts/install.ps1','portable_build/build_portable.ps1'):
        text=(ROOT/name).read_text()
        assert not any(x in text.lower() for x in ('install_translation','portable_llama'))

def test_hymt_is_explicit_current_backend_not_legacy_runtime():
    main=(ROOT/'src/vnvoice/main.py').read_text()
    assert "HY-MT · Offline CPU (thử nghiệm)', 'hymt'" in main
    assert (ROOT/'INSTALL_HYMT.bat').exists()

def test_qwen_translation_uses_managed_runtime_not_retired_backend():
    text=(ROOT/'src/vnvoice/local_translation.py').read_text()
    assert 'local_ai_runtime as runtime' in text
    assert 'runtime.ManagedSession' in text
    assert "backend='local'" in text
    assert 'from .local_translation import local_translate_cues' in (ROOT/'src/vnvoice/main.py').read_text()


def test_missing_online_key_rejected_before_processing(tmp_path, monkeypatch):
    import sys, types
    monkeypatch.setitem(sys.modules, "keyring", types.SimpleNamespace(get_password=lambda *a: None))
    source=tmp_path/'source.mp4';source.touch()
    with pytest.raises(ValueError,match='API key'):
        run_production(Production(str(source),str(tmp_path/'work'),language='zh',target='vi',dub=False))
    assert not (tmp_path/'work').exists()

def test_batch_options_allow_explicit_online_translation():
    assert validate_options(dict(burn=True,dub=False,target='vi',language='zh'))['target']=='vi'
    with pytest.raises(ValueError,match='model Gemini'):
        validate_options(dict(burn=True,dub=False,target='vi',language='zh',translation_model=''))

def test_grouped_layout_and_compact_actions():
    text=(ROOT/'src/vnvoice/main.py').read_text()
    for group in ('Âm thanh','Biên tập'):
        assert f'workspace_page("{group}")' in text or f"workspace_page('{group}')" in text
    assert "inspector_tabs.addTab(subtitle_scroll, 'Kiểu chữ')" in text
    assert 'export_group' in text
    assert 'settings_section(' not in text
    assert 'workspace_dialog("Cảm xúc lời thoại")' not in text
    assert "workspace_dialog('Nhân vật và giọng nói')" not in text
    assert 'panel.setVisible(i == index)' in text
    assert 'speaker_layout.addWidget(cast_panel)' in text
    assert 'self.video_emotion_bank' not in text
    assert 'dub_group_layout.addWidget(self.video_dub_review_btn' in text and 'dub_group_layout.addWidget(self.video_dub_btn' in text
