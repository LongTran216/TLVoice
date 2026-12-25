from pathlib import Path
from vnvoice.premium_visual import FINISHES, studio_surface_style, button_finish_style
from vnvoice.studio_palette import PALETTES


def test_workspace_preserves_tools_and_removes_tabs():
    s=(Path(__file__).parents[1]/'src/vnvoice/main.py').read_text()
    section=s.split('    def _audio_studio_workspace(self):')[1].split('    def _music_library_tab(self):')[0]
    assert 'QTabWidget' not in section and 'QScrollArea()' not in section
    for fn in ('_music_tab','_music_edit_tab','_audio_tab','_music_library_tab'):
        assert section.count('self.'+fn+'()')==1
    assert "self._open_audio_studio_section('edit')" in s
    assert 'toggle.toggled.connect(change)' in section


def test_finishes_and_surface():
    for name in ('gradient','silk','aurora'):
        assert name in FINISHES
        for p in PALETTES.values():
            qss=button_finish_style(p,name)
            assert 'qlineargradient' in qss
            assert 'audioStudioHero' in studio_surface_style(p,name)
            assert 'audioDisclosure' in studio_surface_style(p,name)
