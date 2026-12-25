from vnvoice import asr_evidence_cache as e
from vnvoice.asr_checkpoint import prune_cache
from vnvoice.video_tools import Cue


def test_redirected_cache_is_not_read_or_written(tmp_path):
    wav=tmp_path/'wav'; wav.write_bytes(b'audio')
    model=tmp_path/'model'; model.write_bytes(b'model')
    target=tmp_path/'target'; target.mkdir()
    root=tmp_path/'cache'; root.mkdir()
    (root/'consensus_evidence').symlink_to(target, target_is_directory=True)
    rows=[dict(row=1,reference_text='text',event='speech')]
    assert e.evidence(wav,[Cue(0,1000,'text')],[0],'sensevoice','zh',model,lambda:rows,checkpoint_dir=root)==rows
    assert not list(target.iterdir())


def test_oversized_evidence_not_stored(tmp_path,monkeypatch):
    wav=tmp_path/'wav'; wav.write_bytes(b'audio')
    model=tmp_path/'model'; model.write_bytes(b'model')
    monkeypatch.setattr(e,'MAX_EVIDENCE_BYTES',128)
    rows=[dict(row=1,reference_text='a'*200,event='speech')]
    assert e.evidence(wav,[Cue(0,1000,'text')],[0],'sensevoice','zh',model,lambda:rows,checkpoint_dir=tmp_path/'cache')==rows
    assert not list(tmp_path.rglob('evidence.json'))


def test_prune_redirected_ancestor(tmp_path):
    target=tmp_path/'target'; folder=target/'cache'/('a'*64); folder.mkdir(parents=True)
    entry=folder/'evidence.json'; entry.write_text('{}')
    alias=tmp_path/'alias'; alias.symlink_to(target,target_is_directory=True)
    assert prune_cache(alias/'cache',alias/'other',max_bytes=0,max_entries=0)==0
    assert entry.exists()
