from pathlib import Path

from scripts.audit_architecture import audit, render_markdown


def test_audit_builds_internal_dependency_edges(tmp_path):
    root = tmp_path / 'pkg'
    root.mkdir()
    (root / '__init__.py').write_text('', encoding='utf-8')
    (root / 'a.py').write_text('from .b import thing\n', encoding='utf-8')
    (root / 'b.py').write_text('def thing(): return 1\n', encoding='utf-8')
    result = audit(root)
    assert result['module_count'] == 3
    assert result['import_edge_count'] == 1
    assert result['parse_errors'] == []
    assert 'a' in render_markdown(result)


def test_audit_reports_public_duplicates_and_cycles(tmp_path):
    root = tmp_path / 'pkg'
    root.mkdir()
    (root / '__init__.py').write_text('', encoding='utf-8')
    (root / 'a.py').write_text('from .b import shared\ndef shared(): pass\n', encoding='utf-8')
    (root / 'b.py').write_text('from .a import shared\ndef shared(): pass\n', encoding='utf-8')
    result = audit(root)
    assert 'shared' in result['public_duplicate_symbols']
    assert ['a', 'b'] in result['eager_import_cycles']
