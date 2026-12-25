import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'src/vnvoice/main.py'

def method(name):
    for path in (SOURCE, SOURCE.with_name('story_workspace_controller.py')):
        source = path.read_text(encoding='utf-8')
        node = next((n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == name),None)
        if node is not None:return ast.get_source_segment(source,node)
    raise AssertionError(f'Missing method: {name}')

def test_story_table_does_not_size_columns_from_content():
    code = method('_director_tab')
    assert 'QHeaderView.ResizeToContents' not in code
    assert code.count('setStretchLastSection(False)') == 2
    assert code.count('QAbstractItemView.AdjustIgnored') == 2

def test_story_commands_and_long_names_bounded():
    code = method('_director_tab')
    assert '_CompactCommandBar(assign,assign_all)' in code
    assert 'adv.addWidget(_CompactCommandBar(feedback))' in code
    assert 'AdjustToMinimumContentsLengthWithIcon' in method('_director_refresh')
    assert 'item.setToolTip(s.text.strip())' in method('_director_refresh_page')
