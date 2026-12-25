from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[1]/'src/vnvoice'
def test_timeline_hint():
    tree=ast.parse((ROOT/'pro_timeline.py').read_text())
    hints=[n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('Kéo khối:')]
    assert len(hints)==1 and len(hints[0].splitlines())==2
    assert max(map(len,hints[0].splitlines()))<=55
    assert 'self.selection_info.setWordWrap(True)' in (ROOT/'pro_timeline.py').read_text()
def test_compact_notes():
    s=(ROOT/'main.py').read_text();ast.parse(s)
    for name in ('speaker_note','resource_note','copy_setup'):
        assert name+'.setToolTip(' in s
