import importlib.metadata
from types import SimpleNamespace as S
import pytest
import vnvoice
from vnvoice.asr_checkpoint import checkpoint_path, save_stage, load_stage, RECOVERY_EPOCHS

@pytest.fixture
def assets(tmp_path, monkeypatch):
    wav=tmp_path/'audio.wav'; wav.write_bytes(b'pcm')
    model=tmp_path/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'model')
    monkeypatch.setattr(importlib.metadata,'version',lambda name:'1.2.3')
    return tmp_path,wav,model

@pytest.mark.parametrize('family', sorted(RECOVERY_EPOCHS))
def test_compatible_release_reuses_stage(assets, monkeypatch, family):
    root,wav,model=assets
    monkeypatch.setattr(vnvoice,'__version__','18.0.6rc368')
    old=checkpoint_path(root,wav,model,[family,'zh'])
    save_stage(old,'primary',[S(start=0.,end=1.,text='你好',words=[])],'zh',2.)
    monkeypatch.setattr(vnvoice,'__version__','18.0.6rc369')
    new=checkpoint_path(root,wav,model,[family,'zh'])
    assert old==new and load_stage(new,'primary',2.)[0][0].text=='你好'
    assert new!=checkpoint_path(root,wav,model,[family,'vi'])
    monkeypatch.setattr(importlib.metadata,'version',lambda name:'1.2.4')
    assert new!=checkpoint_path(root,wav,model,[family,'zh'])

def test_unregistered_and_unknown_engine_remain_release_specific(assets,monkeypatch):
    root,wav,model=assets
    a=checkpoint_path(root,wav,model,['other'])
    monkeypatch.setattr(vnvoice,'__version__','next')
    assert a!=checkpoint_path(root,wav,model,['other'])
    def missing(name): raise importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(importlib.metadata,'version',missing)
    a=checkpoint_path(root,wav,model,['lyrics-v1'])
    monkeypatch.setattr(vnvoice,'__version__','later')
    assert a!=checkpoint_path(root,wav,model,['lyrics-v1'])

def test_epoch_bump_and_source_model_invalidation(assets,monkeypatch):
    root,wav,model=assets
    key=lambda:checkpoint_path(root,wav,model,['gap-packed-v2','zh'])
    a=key(); monkeypatch.setitem(RECOVERY_EPOCHS,'gap-packed-v2','new-algorithm'); assert a!=key()
    a=key(); wav.write_bytes(b'changed'); assert a!=key()
    a=key(); (model/'model.bin').write_bytes(b'changed'); assert a!=key()
