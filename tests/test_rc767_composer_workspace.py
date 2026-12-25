import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'src/vnvoice/long_video_workspace.py'

def methods(*names):
    tree=ast.parse(SOURCE.read_text()); cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='LongVideoWorkspace')
    ns={'Path':Path,'QUrl':lambda: 'empty'}
    exec(compile(ast.Module(body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(SOURCE),'exec'),ns)
    return ns

def test_preview_idle_and_queue_gate():
    fn=methods('preview_available')['preview_available']; owner=SimpleNamespace(_queue_active=False,queue=[]); obj=SimpleNamespace(owner=owner)
    assert fn(obj); owner.queue.append(1); assert not fn(obj); owner.queue.clear(); owner._queue_active=True; assert not fn(obj)

def test_stop_releases_source_and_resets_seek():
    fn=methods('stop_preview')['stop_preview']; obj=SimpleNamespace(_preview_player=Mock(),preview_seek=Mock())
    fn(obj); obj._preview_player.stop.assert_called_once(); obj._preview_player.setSource.assert_called_once_with('empty'); obj.preview_seek.setRange.assert_called_once_with(0,0)

def test_stop_without_player():
    methods('stop_preview')['stop_preview'](SimpleNamespace(_preview_player=None,preview_seek=Mock()))

def test_busy_preview_never_loads_source():
    obj=SimpleNamespace(preview_available=lambda:False,status=Mock(),stop_preview=Mock())
    methods('start_preview')['start_preview'](obj,'missing.mp4'); obj.stop_preview.assert_not_called(); obj.status.setText.assert_called_once()

def test_queue_stops_preview_before_worker():
    src=(ROOT/'src/vnvoice/main.py').read_text(); body=src.split('    def _start_next(self):',1)[1].split('\n    def ',1)[0]; assert body.index('composer.stop_preview()')<body.index('self.queue.pop(0)')<body.index('self._launch_worker')

def test_sample_and_final_paths_are_separate():
    src=SOURCE.read_text(); assert "self.last_preview=r['path']" in src and "else: self.last_output=r['path']" in src
