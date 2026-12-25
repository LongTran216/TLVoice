from dataclasses import replace
from vnvoice.video_tools import Cue
from vnvoice.subtitle_acceptance import current_evidence
from vnvoice.subtitle_evidence_store import cache_path, restore_evidence, record_evidence, EPOCH, model_identity


def scope(model='model-v1'):
    return ('source',('sig',),('small','vi',5,True),'','dialogue',model,123,EPOCH)


def test_restart_and_edit(tmp_path):
    cues=[Cue(0,1000,'private words'),Cue(3000,4000,'b')]
    record_evidence(tmp_path,scope(),cues,{0:'match',1:'addition'})
    path=cache_path(tmp_path,scope())
    assert 'private words' not in path.read_text()
    assert current_evidence(restore_evidence(tmp_path,scope(),cues),scope(),cues)=={0:'match',1:'addition'}
    edited=[replace(cues[0],text='changed'),cues[1]]
    assert current_evidence(restore_evidence(tmp_path,scope(),edited),scope(),edited)=={1:'addition'}
    assert restore_evidence(tmp_path,scope('model-v2'),cues) is None


def test_corruption_and_unidentified_model(tmp_path):
    cues=[Cue(0,1000,'a')]
    record_evidence(tmp_path,scope(),cues,{0:'match'})
    cache_path(tmp_path,scope()).write_text('{broken')
    assert restore_evidence(tmp_path,scope(),cues) is None
    assert cache_path(tmp_path,scope(None)) is None
    assert current_evidence(record_evidence(tmp_path,scope(None),cues,{0:'match'}),scope(None),cues)=={0:'match'}


def test_atomic_write_failure_keeps_old_cache(tmp_path,monkeypatch):
    import vnvoice.subtitle_evidence_store as store
    cues=[Cue(0,1000,'a')]
    record_evidence(tmp_path,scope(),cues,{0:'match'})
    def fail(*args): raise OSError('disk')
    monkeypatch.setattr(store.os,'replace',fail)
    new=record_evidence(tmp_path,scope(),cues,{0:'change'})
    assert current_evidence(new,scope(),cues)=={0:'change'}
    assert current_evidence(restore_evidence(tmp_path,scope(),cues),scope(),cues)=={0:'match'}
    assert not list(cache_path(tmp_path,scope()).parent.glob('.evidence-*'))


def test_model_metadata_change(tmp_path,monkeypatch):
    import vnvoice.subtitle_evidence_store as store
    import vnvoice.model_manager as manager
    monkeypatch.setattr(manager,'model_path',lambda name:tmp_path)
    monkeypatch.setattr(store,'version',lambda name:'1')
    assert model_identity('small') is None
    for name in ('model.bin','config.json','tokenizer.json'): (tmp_path/name).write_bytes(b'a')
    before=model_identity('small'); assert before
    (tmp_path/'model.bin').write_bytes(b'bb')
    assert model_identity('small')!=before
