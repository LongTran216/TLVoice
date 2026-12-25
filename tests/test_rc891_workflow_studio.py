from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import ast

SRC=Path(__file__).resolve().parents[1]/'src/vnvoice/long_video_workspace.py'

def method(name, **ns):
    cls=next(n for n in ast.parse(SRC.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name], type_ignores=[]), str(SRC), 'exec'), ns)
    return ns[name]

def test_simple_composer_strings_present():
    code=SRC.read_text()
    for label in ('Nguồn','Xem trước','Cấu hình xuất','Xuất file','Xem thử 20 giây','Xuất MP4'):
        assert label in code
    assert 'ComposerTimeline' not in code
    assert 'generate_timeline_visuals' not in code
    assert 'generate_timeline_detail' not in code
    assert "basic.addRow('Preset',profile_row)" in code

def test_custom_profile_does_not_expand_advanced_options():
    obj=NS(profile=Mock(),advanced_toggle=Mock())
    obj.profile.currentData.return_value='custom'
    method('apply_profile')(obj)
    obj.advanced_toggle.setChecked.assert_not_called()

def test_balanced_profile_updates_real_export_values():
    def combo(values):
        m=Mock(); m.count.return_value=len(values); m.itemData.side_effect=lambda i:values[i]; return m
    obj=NS(profile=Mock(),size=combo([(1280,720),(1920,1080)]),fps=combo([30,24]),bitrate=combo([128,96]),preset=combo(['medium','fast']),codec=combo(['h264','hevc']),fit=combo(['contain','blur']),crf=Mock(),mono=Mock())
    obj.profile.currentData.return_value='balanced'
    method('apply_profile')(obj)
    obj.size.setCurrentIndex.assert_called_once_with(0)
    obj.fps.setCurrentIndex.assert_called_once_with(1)
    obj.bitrate.setCurrentIndex.assert_called_once_with(1)
    obj.crf.setValue.assert_called_once_with(25)
    obj.mono.setChecked.assert_called_once_with(True)
    assert not obj._applying_profile

def test_seek_preview_clamps_to_duration():
    seek=method('seek_preview')
    player=Mock(); player.source().isEmpty.return_value=False; player.duration.return_value=12000; player.isSeekable.return_value=True
    obj=NS(_preview_player=player, preview_available=lambda: True)
    seek(obj,22000); player.setPosition.assert_called_once_with(12000)
    player.setPosition.reset_mock(); seek(obj,-1000); player.setPosition.assert_called_once_with(0)
