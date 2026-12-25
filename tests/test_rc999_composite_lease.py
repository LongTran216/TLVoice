import pytest
from vnvoice import resource_runtime as r, region_model_cache as whisper, rapid_model_cache as ocr

@pytest.mark.parametrize('cache,task', [(whisper,'recognize_region'), (ocr,'preview_ocr')])
@pytest.mark.parametrize('fail', [False,True])
def test_composite_scope_tracks_nested_model(cache,task,fail,monkeypatch,tmp_path):
    mem={'available':8*2**30,'total':16*2**30}
    for module in (r,whisper,ocr): monkeypatch.setattr(module,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(r,'_profile','balanced')
    monkeypatch.setattr(r,'_has_loaded_tts',lambda:False)
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'model')
    clock=[100.]
    monkeypatch.setattr(cache,'monotonic',lambda:clock[0])
    def factory(*a,**kw): return object()
    def run():
        with r._local_model_scope(task='composite evidence'):
            with r._local_model_scope(task=task):
                if cache is whisper: cache.acquire(factory,tmp_path,2)
                else: cache.acquire(tmp_path,2,factory)
            clock[0]=200.
            if fail: raise RuntimeError('failed after nested acquisition')
    whisper.release(); ocr.release()
    try:
        if fail:
            with pytest.raises(RuntimeError,match='failed after'): run()
            assert not cache.status()['cached']
        else:
            run()
            assert cache.status()['cached'] and cache._entry[2]==200.
    finally: whisper.release(); ocr.release()
