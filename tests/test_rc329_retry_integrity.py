import pytest
from vnvoice.speech_verification import retry_reviewed_chunks

@pytest.mark.parametrize('changed',[True,False])
def test_retry_commit_guard(tmp_path,changed):
    p=tmp_path/'chunk.wav';p.write_bytes(b'original')
    report={'model':'medium','chunks':[{'chunk':1,'cer':.5,'review':True}]}
    def guard():
        if changed: raise RuntimeError('reference changed')
    def run():
        return retry_reviewed_chunks(['abc'],[p],report,synthesize=lambda t,p:p.write_bytes(b'new'),acceptable=lambda p:True,reviewer=lambda *a,**kw:{'model':'medium','chunks':[{'cer':.1,'observed':'abc','review':False}]},before_commit=guard)
    if changed:
        with pytest.raises(RuntimeError,match='reference changed'):run()
        assert p.read_bytes()==b'original'
    else:
        assert run()['chunks'][0]['retry']=='accepted'
        assert p.read_bytes()==b'new'
    assert not list(tmp_path.glob('tts-retry-*'))

def test_pipeline_passes_reference_guard(tmp_path,fake_tts,monkeypatch):
    from vnvoice import pipeline,speech_verification as sv
    ref=tmp_path/'ref.wav';ref.write_bytes(b'old')
    out=tmp_path/'out.wav';out.write_bytes(b'old output')
    monkeypatch.setattr(sv,'review_chunks',lambda *a,**kw:{'model':'medium','chunks':[{'chunk':1,'cer':.5,'review':True}]})
    def retry(chunks,files,report,**kw):
        ref.write_bytes(b'new reference')
        kw['before_commit']()
    monkeypatch.setattr(sv,'retry_reviewed_chunks',retry)
    with pytest.raises(RuntimeError,match='Mẫu giọng đã thay đổi'):
        pipeline.synthesize_long('Xin chào.',str(out),reference_audio=str(ref),chunk_size=500,verify_transcript=True,retry_transcript=True)
    assert out.read_bytes()==b'old output'
from test_rc162_document_production import fake_tts
