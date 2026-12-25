import pytest
from vnvoice import resource_runtime as r, region_model_cache as whisper, rapid_model_cache as ocr

@pytest.mark.parametrize('cache,task', [(whisper,'recognize_region'), (ocr,'preview_ocr')])
@pytest.mark.parametrize('failure', ['cache_only','preflight','used_model'])
def test_failed_task_isolates_warm_model(cache, task, failure, monkeypatch, tmp_path):
    memory={'available':8*2**30,'total':16*2**30}
    monkeypatch.setattr(cache,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(r,'memory_snapshot',lambda:memory)
    monkeypatch.setattr(r,'_profile','balanced')
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'model')
    calls=[]
    def factory(*a,**k): calls.append(1); return object()
    def acquire():
        return cache.acquire(factory,tmp_path,2)[0] if cache is whisper else cache.acquire(tmp_path,2,factory)
    def fail(): raise InterruptedError('cancel')
    cache.release()
    try:
        with r._local_model_scope(task=task): first=acquire()
        stamp=cache._entry[2]
        with pytest.raises(InterruptedError):
            with r._local_model_scope(task=task,preflight=fail if failure=='preflight' else None):
                if failure=='used_model': assert acquire() is first
                fail()
        if failure=='used_model': assert not cache.status()['cached']
        else:
            assert cache.status()['cached'] and cache._entry[2]==stamp
        with r._local_model_scope(task=task): second=acquire()
        assert (second is first)==(failure!='used_model')
        assert len(calls)==(2 if failure=='used_model' else 1)
    finally: cache.release()
