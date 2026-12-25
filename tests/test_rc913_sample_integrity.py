from types import SimpleNamespace
from pathlib import Path
import pytest
from vnvoice.long_video_composer import _snapshot, _verify_snapshot, compose_long_video
from test_rc879_workspace_state import method
from test_rc765_long_video_composer import media, OPT

@pytest.mark.parametrize('changed', ['video','audio','music','sample'])
@pytest.mark.parametrize('action', ['replace','delete'])
def test_external_changes_invalidate_sample(tmp_path, changed, action):
    paths={name:tmp_path/(name+'.bin') for name in ['video','audio','music','sample']}
    for p in paths.values(): p.write_bytes(b'original')
    obj=SimpleNamespace(last_preview=str(paths['sample']),_sample_revision=3,_revision=3,_sample_identity=_snapshot(paths.values()))
    valid=method('sample_is_current',_verify_snapshot=_verify_snapshot)
    assert valid(obj)
    p=paths[changed]
    if action=='delete': p.unlink()
    else: p.write_bytes(b'new data longer')
    assert not valid(obj)

def test_real_preview_returns_source_and_output_identity(media):
    v=media/'a.mp4'; a=media/'audio.wav'
    r=compose_long_video([v],a,media/'rc913_sample.mp4',OPT,preview_seconds=.8)
    assert set(r['sample_identity'])=={v.resolve(),a.resolve(),Path(r['path'])}
    _verify_snapshot(r['sample_identity'])


def test_stale_loaded_sample_cannot_resume():
    from unittest.mock import Mock
    obj=SimpleNamespace(_preview_player=Mock(),preview_available=lambda:True,preview_mode=Mock(),sample_is_current=lambda:False,stop_preview=Mock(),status=Mock())
    obj._preview_player.source().isEmpty.return_value=False
    obj.preview_mode.currentIndex.return_value=2
    method('toggle_preview')(obj)
    obj.stop_preview.assert_called_once_with()
    obj._preview_player.play.assert_not_called()
    obj.status.setText.assert_called_once()
