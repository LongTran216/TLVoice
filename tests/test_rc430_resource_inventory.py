from vnvoice.resource_inventory import inventory_roots
import os


def test_inventory(tmp_path):
    p=tmp_path/'a'; p.mkdir(); (p/'one').write_bytes(b'123')
    r=inventory_roots([('a',p),('nested',p/'nested')])
    assert r['rows'][0]['bytes']==3 and len(r['rows'])==1 and r['warnings']


def test_links(tmp_path):
    p=tmp_path/'a'; p.mkdir(); (p/'one').write_bytes(b'123')
    os.link(p/'one',p/'two')
    (p/'link').symlink_to(tmp_path, target_is_directory=True)
    r=inventory_roots([('a',p)])['rows'][0]
    assert r['bytes']==3 and not r['complete']


def test_limit(tmp_path):
    for i in range(5): (tmp_path/str(i)).write_bytes(b'1')
    assert not inventory_roots([('a',tmp_path)],limit=2)['rows'][0]['complete']
