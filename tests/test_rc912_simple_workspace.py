"""RC912 intentional composer UI simplification + conservative strategy evidence."""
import ast
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from vnvoice.recovery_strategy_memory import StrategyDirector
from test_rc879_workspace_state import method,SRC


def seed(d):
    for i in range(2):
        d.observe(f'a{i}','a',1000,100,reviewed=True)
        d.observe(f'b{i}','b',1000,900,reviewed=True)
    return d


def test_reviewed_history_requires_two_independent_observations_per_route():
    d=StrategyDirector(); d.observe('a1','a',1000,100,reviewed=True); d.observe('b1','b',1000,900,reviewed=True)
    d.observe('b1','b',1000,900,reviewed=True)
    assert d.preferred_index(['a','b'])==0
    d.observe('a2','a',1000,100,reviewed=True); d.observe('b2','b',1000,900,reviewed=True)
    assert d.preferred_index(['a','b'])==1 and d.last_source=='reviewed'
    assert d.reviewed.report()['b']['attempts']==2


def test_live_results_do_not_pool_with_positive_selected_history():
    d=seed(StrategyDirector())
    assert d.preferred_index(['a','b'])==1
    d.observe('b0','b',1000,0)
    assert d.preferred_index(['a','b'])==0 and d.last_source=='baseline'
    d.observe('a0','a',1000,1000)
    assert d.preferred_index(['b','a'])==1 and d.last_source=='live'
    assert d.live.report()['b']==dict(attempts=1,target_ms=1000,gain_ms=0)
    assert d.reviewed.report()['b']==dict(attempts=2,target_ms=2000,gain_ms=1800)
    d.observe('b0','b',1000,1000)
    assert d.live.report()['b']['attempts']==1


def test_unaffordable_and_unknown_routes_never_displace_baseline():
    d=seed(StrategyDirector()); assert d.preferred_index([None,'b'])==0
    assert d.preferred_index(['a',None])==0
    d.observe('l','a',100,0); assert d.preferred_index(['a','b'])==0


@pytest.mark.parametrize('cached', [False,True])
def test_sample_button_routes_to_exactly_one_operation(cached):
    obj=NS(sample_is_current=lambda:cached,play_sample=Mock(),export=Mock())
    method('play_or_create_sample')(obj)
    if cached:
        obj.play_sample.assert_called_once_with(); obj.export.assert_not_called()
    else:
        obj.export.assert_called_once_with(True); obj.play_sample.assert_not_called()


@pytest.mark.parametrize('sample,nv,na,expected,enabled',[(False,0,0,'Xem thử 20 giây',False),(False,1,1,'Xem thử 20 giây',True),(True,1,1,'Xem mẫu',True)])
def test_sample_button_label_and_state(sample,nv,na,expected,enabled):
    obj=NS(preview_mode=Mock(),sample_is_current=lambda:sample, sample_button=Mock(),preview_hint=Mock(),_preview_path='',clips=Mock(),audio=Mock(),sync_transport=Mock(),apply_monitor_audio=Mock())
    obj.preview_mode.currentIndex.return_value=0;obj.clips.count.return_value=nv;obj.audio.count.return_value=na
    method('update_preview_actions')(obj)
    obj.sample_button.setText.assert_called_once_with(expected); obj.sample_button.setEnabled.assert_called_once_with(enabled)


def test_simple_workspace_never_instantiates_composer_timeline_or_decoder():
    text=SRC.read_text(); tree=ast.parse(text)
    assert not any(isinstance(n,ast.ImportFrom) and 'composer_timeline' in (n.module or '') for n in ast.walk(tree))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    for name in ('source_timeline','generate_timeline_visuals','generate_timeline_detail','preview_modes','preview_menu','profile_buttons','panel_toggles'):
        assert not any(isinstance(n,ast.Attribute) and n.attr==name for n in ast.walk(cls))
    assert "config_menu.addAction('Kiểm tra nguồn',self.inspect)" in text
    assert "'composer/layout/simple_splitter_v2'" in text
    assert "self.live_frame.setChecked(False" in text
    assert "self.preview_controls.setStyleSheet(preview_transport_style" in text
    assert "screen.on_play_pause=self.toggle_preview" in text
    assert "screen.on_fullscreen_toggle=self.fullscreen_preview" in text
    assert "self.owner.enqueue(compose_long_video" in text


def test_fullscreen_stop_releases_player_and_closes_dialog():
    obj=NS(_preview_player=Mock(),_preview_path='old',_fullscreen_dialog=Mock(),preview_seek=Mock(),_preview_screen=Mock())
    method('stop_preview',QUrl=lambda:'empty')(obj)
    obj._fullscreen_dialog.accept.assert_called_once();obj._preview_player.stop.assert_called_once();obj._preview_player.setSource.assert_called_once_with('empty')
    obj._preview_screen.cancel_click.assert_called_once();obj._preview_screen.hide.assert_called_once();assert obj._preview_path==''
