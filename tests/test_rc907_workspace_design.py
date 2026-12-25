from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.composer_design import composer_style
from vnvoice.studio_palette import studio_palette
from vnvoice.composer_timeline import seek_target
from test_rc879_workspace_state import method,SRC

@pytest.mark.parametrize('theme',['dark','light','royal_amethyst','ink_jade'])
def test_theme(theme):
    p=studio_palette(theme); css=composer_style(theme)
    for c in (p.accent,p.secondary,p.disabled,p.focus,p.text): assert c in css
    assert 'QToolButton:checked' in css

@pytest.mark.parametrize('s,expected',[(0,(0,0)),(1.25,(0,1250)),(2,(1,0)),(3.25,(1,1250)),(8,None),(-1,None)])
def test_seek_target(s,expected): assert seek_target((0,2,8),s)==expected

def test_seek_does_not_touch_unseekable_player():
    p=Mock(); p.source().isEmpty.return_value=False; p.duration.return_value=5000; p.isSeekable.return_value=False
    o=NS(_preview_player=p,preview_available=lambda:True)
    seek=method('seek_preview'); seek(o,2000); p.setPosition.assert_not_called()
    p.isSeekable.return_value=True; seek(o,2000); p.setPosition.assert_called_once_with(2000)

def test_seek_does_not_run_while_queue_busy():
    p=Mock(); o=NS(_preview_player=p,preview_available=lambda:False); method('seek_preview')(o,2000); p.setPosition.assert_not_called()

def test_layout_order_and_style():
    main=(SRC.parent/'main.py').read_text(); assert 'layout.addWidget(options_toggle)\n        layout.addWidget(opts)\n        layout.addWidget(export_toggle)\n        layout.addWidget(export_group)' in main
    assert 'composer.apply_theme()' in main
    assert 'ComposerTimeline' not in SRC.read_text()
    assert 'preview_transport_style' in SRC.read_text()
