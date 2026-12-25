import pytest
from vnvoice import resource_runtime as r, region_model_cache as w, rapid_model_cache as o

@pytest.mark.parametrize('kind', ['whisper','ocr'])
@pytest.mark.parametrize('retry_fails', [False, True])
def test_retry_after_nested_failure(kind, retry_fails, monkeypatch, tmp_path):
    mem={'available':8*2**30,'total':16*2**30}
    for m in (r,w,o): monkeypatch.setattr(m,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(r,'_profile','balanced')
    monkeypatch.setattr(r,'_has_loaded_tts',lambda:False)
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'model')
    calls=[]
    def factory(*a,**kw):
        if retry_fails and calls: raise RuntimeError('load failed')
        obj=object(); calls.append(obj); return obj
    cache=w if kind=='whisper' else o
    def acquire():
        return w.acquire(factory,tmp_path,2)[0] if kind=='whisper' else o.acquire(tmp_path,2,factory)
    w.release(); o.release()
    try:
        with r._local_model_scope(task='composite evidence'):
            first=acquire()
            with pytest.raises(ValueError):
                with r._local_model_scope(task='nested evidence'):
                    assert acquire() is first
                    raise ValueError('inference failed')
            assert cache.status()['cached']
            if retry_fails:
                with pytest.raises(RuntimeError): acquire()
                assert not cache.status()['cached']
            else:
                second=acquire()
                assert second is not first
                assert acquire() is second
                assert len(calls)==2
        assert cache.status()['cached'] == (not retry_fails)
    finally: w.release(); o.release()
