import wave
import pytest
from vnvoice import pipeline, service, narration_content_cache
from test_rc162_document_production import fake_tts

@pytest.fixture
def revision_setup(tmp_path, fake_tts, monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1')
    monkeypatch.setattr(narration_content_cache,'local_model_profile',lambda:'test-model')
    def synth(text,path,**kw):
        fake_tts.append(text)
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,8000,0,'NONE',''))
            w.writeframes(b'\x00\x10\x00\xf0'*400)
    monkeypatch.setattr(service.engine,'synthesize',synth)
    monkeypatch.setattr('vnvoice.narration_intelligence.narration_chunks',lambda text,*a,**k:text.split('|'))
    def run(text,**kw):
        reports=[]
        opts={'project_name':'Truyen A','performance_callback':reports.append}
        opts.update(kw)
        pipeline.synthesize_long(text,str(tmp_path/'out.wav'),**opts)
        return reports[0]
    return run,fake_tts

def test_revision_move_insert_delete(revision_setup):
    run,calls=revision_setup
    run('A|B|C')
    result=run('C|D|A')
    assert calls==['A','B','C','D']
    assert result['revision_hits']==2
    assert result['new_chunks']==1
    assert run('A|C')['revision_hits']==2
    assert len(calls)==4

def test_revision_scope_and_forced(revision_setup):
    run,calls=revision_setup
    run('A|B')
    assert run('B|A',regenerate_chunks=[1])['revision_hits']==1
    assert calls==['A','B','B']
    assert run('A|B',project_name='Other')['new_chunks']==2
    assert run('A|B',voice='Other')['new_chunks']==2

def test_revision_corrupt_source(revision_setup):
    run,calls=revision_setup
    run('A|B')
    folder=next(pipeline.PROJECT_DIR.glob('*/progress.json')).parent
    (folder/'chunk_00001.wav').write_bytes(b'broken')
    result=run('B|A|C')
    assert result['revision_hits']==1 and result['new_chunks']==2

def test_revision_requires_offline_and_inventory(revision_setup,monkeypatch):
    run,calls=revision_setup
    run('A|B')
    monkeypatch.delenv('HF_HUB_OFFLINE')
    assert run('B|A')['revision_hits']==0
    monkeypatch.setenv('HF_HUB_OFFLINE','1')
    monkeypatch.setattr(narration_content_cache,'local_model_profile',lambda:None)
    assert run('A|C')['revision_hits']==0
