import json
from concurrent.futures import ThreadPoolExecutor
from vnvoice.autonomous import atomic_json
from vnvoice.quality_cli import inspect_installation
from vnvoice import __version__

def test_atomic_concurrent(tmp_path):
    p=tmp_path/'state.json'
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: atomic_json(p, {'i':i}), range(20)))
    assert json.loads(p.read_text(encoding="utf-8"))['i'] in range(20)
    assert list(tmp_path.iterdir()) == [p]

def test_version():
    assert inspect_installation()['version']==__version__
