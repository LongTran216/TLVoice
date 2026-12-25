from types import SimpleNamespace
from vnvoice.dependency_audit import audit_dependencies

def pkg(name, *requires):
    return SimpleNamespace(metadata={'Name': name},version='1',requires=requires)

def test_closure(tmp_path):
    p=tmp_path/'pyproject.toml';p.write_text('[project]\nname="vnvoice"\ndependencies=["Core"]\n[project.optional-dependencies]\nextra=["Optional; sys_platform == \'win32\'"]\n')
    r=audit_dependencies(p,[pkg('core','Indirect'),pkg('Indirect','core'),pkg('Optional','Extra_Dep; extra == "x"'),pkg('extra-dep'),pkg('orphan'),pkg('torch','TorchDep'),pkg('TorchDep')]); d={x['name']:x for x in r['packages']}
    assert d['core']['status']=='Bắt buộc'
    assert d['indirect']['status']=='Phụ thuộc chính'
    assert d['extra-dep']['status']=='Phụ thuộc tùy chọn'
    assert d['torchdep']['status']=='Phụ thuộc tùy chọn'
    assert d['orphan']['status'].startswith('Chưa rõ')
    assert d['indirect']['required_by']==['core']

def test_invalid_and_duplicate(tmp_path):
    p=tmp_path/'pyproject.toml';p.write_text('[project]\nname="vnvoice"\ndependencies=["bad ???"]')
    r=audit_dependencies(p,[pkg('x'),pkg('X')]);assert len(r['warnings'])==2

def test_quarantine_size(tmp_path):
    from vnvoice.model_quarantine import quarantine, inventory, restore
    h=tmp_path/'hub';h.mkdir();p=h/'models--example--test';p.mkdir();(p/'model.bin').write_bytes(b'1234');(p/'snapshot').symlink_to('model.bin')
    token=quarantine(p.name,h)
    assert inventory(h)[0]['bytes']==4
    restore(token,h)
    assert inventory(h)[0]['bytes']==0
