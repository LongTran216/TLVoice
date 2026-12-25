from vnvoice.stage_report import stage_rows, stage_text
from vnvoice.quality_center import record, recent


def test_stage_sort_and_mean():
    m = {'stages': {'inner': {'seconds': 2, 'calls': 2}, 'outer': {'seconds': 3, 'calls': 1}}}
    assert stage_rows(m) == [('outer', 3, 1, 3), ('inner', 2, 2, 1)]
    assert 'không cộng' in stage_text(m)


def test_invalid_metrics():
    assert stage_rows({'stages': {'bad': {'seconds': float('nan'), 'calls': 1}, 'zero': {'seconds': 2, 'calls': 0}}}) == []
    assert stage_rows(None) == []


def test_stage_report_separate(tmp_path):
    m = {'stages': {'vad': {'seconds': 1, 'calls': 2}}, 'counters': {'local_region_hits': 3}}
    record(tmp_path, 'Speaker classification stages', None, metrics=m, scope='execution stages; inclusive; not output quality')
    assert not recent(tmp_path, scope_prefix='execution only')
    r = recent(tmp_path, scope_prefix='execution stages;')[0]
    assert 'local_region_hits: 3' in stage_text(r['metrics'])


def test_worker_result_metrics_pickle():
    import pickle
    from vnvoice.voice_classifier import CueResults
    result = CueResults()
    result.performance = {'stages': {'vad': {'seconds': 1, 'calls': 1}}}
    restored = pickle.loads(pickle.dumps(result))
    assert restored.performance == result.performance


def test_both_gui_paths_forward_metrics():
    import ast
    from pathlib import Path
    tree = ast.parse((Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py').read_text(encoding='utf-8'))
    for name in ('_video_binary_retry_done', '_video_combined_done'):
        method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
        calls = [n for n in ast.walk(method) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == '_video_direct_gender_done']
        assert len(calls) == 1
        assert any(k.arg == 'stage_performance' for k in calls[0].keywords)
