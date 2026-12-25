import os
from vnvoice.model_duplicates import audit_duplicates, format_duplicates


def test_content_not_size(tmp_path):
    for name,data in [('a.onnx',b'abc'),('b.gguf',b'abc'),('c.bin',b'abd'),('d.txt',b'abc')]:
        (tmp_path/name).write_bytes(data)
    r=audit_duplicates([tmp_path],min_bytes=1)
    assert len(r['groups'])==1 and r['groups'][0]['duplicate_logical_bytes']==3
    assert r['hash_bytes']==9 and r['complete']
    assert 'không phải dung lượng thu hồi' in format_duplicates(r)


def test_hardlink_overlap(tmp_path):
    a=tmp_path/'a.onnx';a.write_bytes(b'abc')
    os.link(a,tmp_path/'b.onnx')
    r=audit_duplicates([tmp_path,tmp_path],min_bytes=1)
    assert not r['groups'] and r['hardlink_aliases']==1 and r['hash_bytes']==0


def test_blob_and_budget(tmp_path):
    b=tmp_path/'blobs';b.mkdir();(b/'hash').write_bytes(b'abc')
    (tmp_path/'a.onnx').write_bytes(b'abc')
    assert len(audit_duplicates([tmp_path],min_bytes=1)['groups'])==1
    r=audit_duplicates([tmp_path],min_bytes=1,hash_budget=5)
    assert not r['complete'] and not r['groups'] and r['hash_bytes']==0


def test_symlink_and_limit(tmp_path):
    a=tmp_path/'a.onnx';a.write_bytes(b'abc');(tmp_path/'b.onnx').symlink_to(a)
    r=audit_duplicates([tmp_path],min_bytes=1)
    assert not r['complete'] and not r['groups']
    assert not audit_duplicates([tmp_path],min_bytes=1,max_entries=1)['complete']


def test_mutation(tmp_path,monkeypatch):
    import vnvoice.model_duplicates as m
    a=tmp_path/'a.onnx';a.write_bytes(b'abc');(tmp_path/'b.onnx').write_bytes(b'abc')
    original=m._digest
    def mutate(p,s):
        value=original(p,s)
        if p==a: p.write_bytes(b'longer')
        return value
    monkeypatch.setattr(m,'_digest',mutate)
    r=m.audit_duplicates([tmp_path],min_bytes=1)
    assert not r['groups'] and not r['complete']
