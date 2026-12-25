"""Static regression checks for recoverable dubbing controls (no Qt display needed)."""
import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'src' / 'vnvoice' / 'main.py'

def test_dubbing_registers_error_recovery():
    code = SOURCE.read_text(encoding='utf-8')
    tree = ast.parse(code)
    methods = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert '_video_dubbing_failed' in methods
    assert '_video_restore_dubbing_controls' in methods
    dub = ast.get_source_segment(code, methods['_video_generate_dubbing'])
    assert 'on_error=self._video_dubbing_failed' in dub
    assert 'self._video_restore_dubbing_controls()' in dub

def test_task_failure_has_callback_and_retry_message():
    code = SOURCE.read_text(encoding='utf-8')
    tree = ast.parse(code)
    methods = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert 'on_error=None' in ast.get_source_segment(code, methods['enqueue'])
    failed = ast.get_source_segment(code, methods['_task_failed'])
    assert 'recovery(error)' in failed
    assert 'THỬ LẠI' in failed
