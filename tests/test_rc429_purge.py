import pytest
from pathlib import Path
from vnvoice.model_quarantine import quarantine, restore, inventory, purge

@pytest.fixture
def held(tmp_path):
    hub=tmp_path/'hub';hub.mkdir();name='models--other--example';p=hub/name;p.mkdir();(p/'weights').write_bytes(b'abc');token=quarantine(name,hub)
    return hub,name,token

def test_purge(held):
    hub,name,token=held
    assert purge(token,hub,confirmation=name)==name
    assert inventory(hub)[0]['status']=='purged'
    with pytest.raises(ValueError):restore(token,hub)

def test_wrong_confirmation(held):
    hub,name,token=held
    with pytest.raises(ValueError):purge(token,hub,confirmation='wrong')
    assert inventory(hub)[0]['status']=='ready'

def test_conflict(held):
    hub,name,token=held;(hub/name).mkdir()
    with pytest.raises(ValueError):purge(token,hub,confirmation=name)
    assert inventory(hub)[0]['status']=='conflict'

def test_interrupted(held,monkeypatch):
    hub,name,token=held
    def fail(*a):raise OSError('interrupted')
    monkeypatch.setattr('vnvoice.model_quarantine.shutil.rmtree',fail)
    with pytest.raises(OSError):purge(token,hub,confirmation=name)
    assert inventory(hub)[0]['status']=='purge_interrupted'
    with pytest.raises(ValueError):restore(token,hub)
    with pytest.raises(ValueError):purge(token,hub,confirmation=name)

def test_external_link(held,tmp_path):
    hub,name,token=held
    outside=tmp_path/'outside';outside.write_text('keep')
    payload=Path(inventory(hub)[0]['path'])/'payload'
    (payload/'link').symlink_to(outside)
    with pytest.raises(ValueError):purge(token,hub,confirmation=name)
    assert outside.read_text()=='keep'
