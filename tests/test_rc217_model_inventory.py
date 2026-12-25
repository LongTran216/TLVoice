from vnvoice.model_manager import inspect_model, model_path, inventory, inventory_summary, model_display
from pathlib import Path

def test_inventory_states(tmp_path):
    p = model_path('small', tmp_path)
    assert inspect_model('small', tmp_path)['state'] == 'missing'
    p.mkdir(parents=True)
    (p/'model.bin').write_bytes(b'abc')
    assert inspect_model('small', tmp_path)['state'] == 'partial'
    for name in ('config.json','tokenizer.json'):
        (p/name).write_bytes(b'x')
    item = inspect_model('small', tmp_path)
    assert item['ready'] and item['state']=='unverified'
    assert 'chưa thử suy luận' in model_display(item)[1]
    assert inventory_summary(inventory(tmp_path)) == {'ready':1,'total':6,'bytes':5,'scan_complete':True}

def test_scan_race(tmp_path, monkeypatch):
    p = model_path('small', tmp_path); p.mkdir(parents=True)
    f=p/'temp.bin'; f.write_bytes(b'x')
    original=Path.stat
    def stat(self,*a,**kw):
        if self==f: raise PermissionError('busy')
        return original(self,*a,**kw)
    monkeypatch.setattr(Path,'stat',stat)
    item=inspect_model('small',tmp_path)
    assert not item['scan_complete'] and item['state']=='scan_error'
    assert not inventory_summary([item])['scan_complete']

def test_no_symlink_directory_traversal(tmp_path):
    p=model_path('small',tmp_path);p.mkdir(parents=True)
    outside=tmp_path/'outside';outside.mkdir();(outside/'big').write_bytes(b'x'*100)
    (p/'link').symlink_to(outside,target_is_directory=True)
    assert inspect_model('small',tmp_path)['bytes']==0
