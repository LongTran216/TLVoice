from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
from vnvoice.startup_scope_audit import unresolved_globals
path = root / 'src/vnvoice/main.py'
issues = unresolved_globals(path.read_text(encoding='utf-8'), str(path))
for scope, line, name in issues:
    print(f'{scope}:{line}: unresolved global {name}')
print(f'Startup scope audit: {len(issues)} unresolved global(s); static check only')
raise SystemExit(bool(issues))
