from pathlib import Path
import ast
from vnvoice.compact_commands import command_positions, command_columns, command_height

def test_balanced_rows():
    assert command_positions(7,3)==[(0,0),(0,1),(0,2),(1,0),(1,1),(2,0),(2,1)]
    assert command_positions(0,3)==[]

def test_layout_invariants():
    for count in range(1,101):
        for capacity in range(1,count+1):
            cols=command_columns(capacity*100+(capacity-1)*5,100,count)
            positions=command_positions(count,cols)
            assert len(set(positions))==count
            rows=max(r for r,c in positions)+1
            sizes=[sum(r==row for r,c in positions) for row in range(rows)]
            assert max(sizes)-min(sizes)<=1
            assert max(sizes)<=capacity
            assert command_height(count,cols,28)==rows*28+(rows-1)*5

def test_live_reflow_hooks():
    text=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.ClassDef) and n.name=='_CompactCommandBar')
    body=ast.unparse(node)
    assert 'button.installEventFilter(self)' in body
    assert 'self._layout_timer = QTimer(self)' in body
    assert 'QEvent.LayoutRequest' in body
    assert 'command_positions(len(visible), columns)' in body
