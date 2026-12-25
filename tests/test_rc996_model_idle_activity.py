import pytest
from vnvoice import resource_runtime as r, region_model_cache as whisper, rapid_model_cache as ocr

@pytest.mark.parametrize('cache,task',[(whisper,'recognize_region'),(ocr,'preview_ocr')])
def test_cache_only_task_does_not_renew_model(cache,task,monkeypatch,tmp_path):
    clock=[0.]; memory={'available':8*2**30,'total':16*2**30}
    class Timer:
        def __init__(self,*args): pass
        def start(self): pass
        def cancel(self): pass
    monkeypatch.setattr(cache,'Timer',Timer)
    monkeypatch.setattr(cache,'monotonic',lambda:clock[0])
    monkeypatch.setattr(cache,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(r,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(r,'_profile','balanced')
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'model')
    calls=[]
    def factory(*a,**k): calls.append(1); return object()
    def acquire():
        return cache.acquire(factory,tmp_path,2)[0] if cache is whisper else cache.acquire(tmp_path,2,factory)
    cache.release()
    try:
        with r._local_model_scope(task=task):
            first=acquire(); clock[0]=10
        assert cache._entry[2]==10
        for t in (30,60,90):
            clock[0]=t
            with r._local_model_scope(task=task): pass
            assert cache._entry[2]==10
        clock[0]=101
        with r._local_model_scope(task=task):
            assert not cache.status()['cached']
            assert acquire() is not first
        assert len(calls)==2
        clock[0]=120
        with r._local_model_scope(task=task):
            acquire(); clock[0]=140
        assert cache._entry[2]==140
        assert len(calls)==2
    finally: cache.release()
