from pathlib import Path
import ast

def test_explicit_layout_order():
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    tree=ast.parse(source)
    node=next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name=='_video_tab')
    code=ast.get_source_segment(source,node)
    markers=['editor_layout.addWidget(self.pro_timeline)', 'editor_layout.addWidget(self.video_status)', 'layout.addWidget(editor_surface, 1)', 'layout.addWidget(options_toggle)', 'layout.addWidget(opts)', 'layout.addWidget(export_toggle)', 'layout.addWidget(export_group)']
    positions=[code.index(m) for m in markers]
    assert positions==sorted(positions)
    assert 'layout.indexOf(opts)' not in code.replace('# Explicit ownership and order: never use indexOf(opts) before insertion.', '')
