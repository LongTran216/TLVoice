import hashlib
import io
from pathlib import Path
import pytest
from vnvoice import visual_model_setup as setup


def test_download_reuse(tmp_path, monkeypatch):
    data=b'fake model'; monkeypatch.setattr(setup,'SHA',hashlib.sha256(data).hexdigest())
    model,_,_=setup.paths(tmp_path)
    setup.fetch_yunet(model,lambda *a,**kw:io.BytesIO(data))
    assert model.read_bytes()==data
    setup.fetch_yunet(model,lambda *a,**kw:pytest.fail('unexpected download'))


def test_wrong_hash_preserves_existing(tmp_path):
    model,_,_=setup.paths(tmp_path)
    with pytest.raises(ValueError): setup.fetch_yunet(model,lambda *a,**kw:io.BytesIO(b'bad'))
    assert not model.exists()
    model.write_bytes(b'old')
    with pytest.raises(ValueError): setup.fetch_yunet(model)
    assert model.read_bytes()==b'old'


def test_clone_staging(tmp_path):
    _,repo,weights=setup.paths(tmp_path)
    def clone(args,**kwargs):
        assert args[4]==setup.REPO
        target=Path(args[-1]);(target/'model').mkdir(parents=True);(target/'model'/'Model.py').touch()
        (target/'weight').mkdir();(target/'weight'/weights.name).write_bytes(b'x'*2048)
    setup.install_repo(repo,weights,clone)
    assert setup.valid_repo(repo,weights)
    setup.install_repo(repo,weights,lambda *a,**kw:pytest.fail('unexpected clone'))


def test_incomplete_clone_not_published(tmp_path):
    _,repo,weights=setup.paths(tmp_path)
    with pytest.raises(ValueError): setup.install_repo(repo,weights,lambda *a,**kw:None)
    assert not repo.exists()


def test_discovery_requires_both(tmp_path,monkeypatch):
    model,repo,weights=setup.paths(tmp_path)
    assert setup.installed_paths(tmp_path)==[]
    monkeypatch.setattr(setup,'valid_yunet',lambda p:True)
    monkeypatch.setattr(setup,'valid_repo',lambda *a:True)
    assert setup.installed_paths(tmp_path)==list(map(str,(model,repo,weights)))


def test_lfs_pointer_rejected(tmp_path):
    _,repo,weights=setup.paths(tmp_path)
    (repo/'model').mkdir(parents=True);(repo/'model'/'Model.py').touch()
    weights.parent.mkdir();weights.write_bytes(b'version https://git-lfs'+b'x'*2048)
    assert not setup.valid_repo(repo,weights)
