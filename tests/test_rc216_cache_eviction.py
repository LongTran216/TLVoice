from vnvoice.cache_eviction import fingerprint, safe_evict
from vnvoice.asr_checkpoint import prune_cache
from vnvoice import decoded_audio_cache as pcm
import pytest


def test_unchanged_and_replaced(tmp_path):
    p=tmp_path/'cache'; p.write_bytes(b'old'); stamp=fingerprint(p)
    p.write_bytes(b'new longer')
    assert not safe_evict(tmp_path,p,stamp)
    assert p.read_bytes()==b'new longer'
    assert safe_evict(tmp_path,p,fingerprint(p))


def test_root_symlink_never_evicted(tmp_path):
    real=tmp_path/'real'; real.mkdir(); folder=real/('a'*64); folder.mkdir(); p=folder/'primary.json'; p.write_text('x')
    z=real/('b'*64+'.zip'); z.write_bytes(b'x')
    link=tmp_path/'link'
    try: link.symlink_to(real,target_is_directory=True)
    except OSError: pytest.skip('symlink unavailable')
    assert prune_cache(link,link/'active',max_bytes=0,max_entries=0)==0
    pcm.prune(link,link/'active')
    assert p.exists() and z.exists()
    assert not safe_evict(link,link/z.name,fingerprint(z))


def test_quota_preserves_active_and_unrelated(tmp_path,monkeypatch):
    monkeypatch.setattr(pcm,'LIMIT',1)
    active=tmp_path/('a'*64+'.zip'); old=tmp_path/('b'*64+'.zip'); unrelated=tmp_path/'user.zip'
    for p in (active,old,unrelated): p.write_bytes(b'123')
    pcm.prune(tmp_path,active)
    assert active.exists() and unrelated.exists() and not old.exists()


def test_stage_prune_preserves_unrelated(tmp_path):
    active=tmp_path/('a'*64); old=tmp_path/('b'*64)
    for p in (active,old): p.mkdir(); (p/'primary.json').write_text('x'); (p/'user.json').write_text('user')
    assert prune_cache(tmp_path,active,max_bytes=0,max_entries=0)==1
    assert (active/'primary.json').exists() and (old/'user.json').exists()
