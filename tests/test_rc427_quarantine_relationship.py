import json
from pathlib import Path
import pytest
from vnvoice.model_quarantine import quarantine, restore, inventory
from vnvoice.story_address import AddressContext
from vnvoice.story_unified import CharacterIndex

@pytest.fixture
def hub(tmp_path):
    p=tmp_path/'hub';p.mkdir();return p

def repo(hub,name='models--other--example'):
    p=hub/name;p.mkdir();(p/'weights.bin').write_bytes(b'abc');return p

def test_round_trip(hub):
    p=repo(hub);token=quarantine(p.name,hub)
    assert not p.exists() and inventory(hub)[0]['status']=='ready'
    assert Path(restore(token,hub))==p and (p/'weights.bin').read_bytes()==b'abc'
    assert inventory(hub)[0]['status']=='no_payload'

@pytest.mark.parametrize('name',['../outside','models--Systran--faster-whisper-medium','datasets--a--b','models--a--..'])
def test_block(hub,name):
    with pytest.raises(ValueError):quarantine(name,hub)

def test_conflict(hub):
    p=repo(hub);token=quarantine(p.name,hub);repo(hub)
    assert inventory(hub)[0]['status']=='conflict'
    with pytest.raises(FileExistsError):restore(token,hub)
    assert (p/'weights.bin').exists()

def test_internal_snapshot_link(hub):
    p=repo(hub);(p/'snapshots').mkdir();(p/'snapshots'/'weights').symlink_to('../weights.bin')
    token=quarantine(p.name,hub);restore(token,hub)
    assert (p/'snapshots'/'weights').read_bytes()==b'abc'

def test_external_link(hub):
    p=repo(hub);(p/'external').symlink_to(hub.parent)
    with pytest.raises(ValueError):quarantine(p.name,hub)
    assert p.exists()

def test_forged_manifest(hub):
    p=repo(hub);token=quarantine(p.name,hub)
    manifest=hub.parent/'hub.vnvoice-quarantine'/token/'restore.json'
    manifest.write_text(json.dumps({'version':1,'repo':'../outside'}))
    with pytest.raises(ValueError):restore(token,hub)
    assert inventory(hub)[0]['status']=='invalid'

def test_interrupted_move(hub,monkeypatch):
    p=repo(hub)
    def fail(*args):raise OSError('interrupted')
    monkeypatch.setattr(Path,'rename',fail)
    with pytest.raises(OSError):quarantine(p.name,hub)
    assert p.exists() and inventory(hub)[0]['status']=='no_payload'

@pytest.mark.parametrize('text,expected',[('Đại tỷ của Tần Dịch là Tần Trinh.', 'Tần Trinh'),('Đại tỷ của Tần Dịch không phải là Tần Trinh.',None),('Nếu đại tỷ của Tần Dịch là Tần Trinh.',None),('Đại tỷ của Tần Dịch là Tần Trinh và Tần Hoa.',None)])
def test_possessive_relationship(text,expected):
    names=['Tần Dịch','Tần Trinh','Tần Hoa'];ctx=AddressContext(CharacterIndex([],{n.casefold():n for n in names}))
    ctx.narration(text);assert ctx.recipient('Tần Dịch','Đại tỷ, chào.')==expected
