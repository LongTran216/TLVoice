import hashlib
import os
from collections import namedtuple
from vnvoice import composer_cycle_cache as cache
from vnvoice import long_video_composer as composer
from vnvoice.composer_cache_manager import maintain_cache


def test_single_pass_cache(tmp_path, monkeypatch):
    src=tmp_path/'source'; src.write_bytes(b'abc'*1000000)
    root=tmp_path/'.vnvoice-cycle-cache'; key='a'*64
    def redundant(*args): raise AssertionError('redundant full read')
    monkeypatch.setattr(cache,'digest',redundant)
    cache.store(root,key,src,lambda:None)
    assert (root/(key+'.sha256')).read_text()==hashlib.sha256(src.read_bytes()).hexdigest()
    dest=tmp_path/'restored'
    assert cache.restore(root,key,dest,lambda:None)
    assert dest.read_bytes()==src.read_bytes()
    (root/(key+'.mp4')).write_bytes(b'corrupt')
    assert not cache.restore(root,key,dest,lambda:None)
    assert not dest.exists()


def test_low_disk_restore(tmp_path,monkeypatch):
    src=tmp_path/'source'; src.write_bytes(b'abc')
    root=tmp_path/'cache'; key='a'*64
    cache.store(root,key,src,lambda:None)
    usage=namedtuple('Usage','total used free')
    monkeypatch.setattr(cache.shutil,'disk_usage',lambda p:usage(100,99,1))
    dest=tmp_path/'dest'
    assert not cache.restore(root,key,dest,lambda:None)
    assert not dest.exists()


def test_probe_repeated_sources(tmp_path,monkeypatch):
    src=tmp_path/'source.mp4'; src.write_bytes(b'x')
    calls=[]
    def probe(path,cancel):
        calls.append(path)
        return {'streams':[{'codec_type':'video','duration':'2'},{'codec_type':'audio','duration':'3'}]}
    monkeypatch.setattr(composer,'_probe',probe)
    result=composer.inspect_composition([src,src],[src,src])
    assert len(calls)==1
    assert result['cycle_seconds']==4 and result['audio_seconds']==6


def test_hardlink_cleanup_accounting(tmp_path):
    root=tmp_path/'.vnvoice-mux-cache'; root.mkdir()
    entry=root/('a'*64+'.mp4'); entry.write_bytes(b'abc')
    final=tmp_path/'final.mp4'; os.link(entry,final)
    result=maintain_cache(tmp_path,True)[root.name]
    assert result['bytes']==3 and result['freed']==0
    assert final.read_bytes()==b'abc'
