import pytest
from vnvoice import resource_runtime as r, region_model_cache as whisper, rapid_model_cache as ocr

@pytest.mark.parametrize('failed', ['whisper','ocr','none'])
@pytest.mark.parametrize('outer_fail', [False, True])
def test_caught_nested_failure(failed, outer_fail, monkeypatch, tmp_path):
    mem={'available':8*2**30,'total':16*2**30}
    for module in (r,whisper,ocr): monkeypatch.setattr(module,'memory_snapshot',lambda:mem)
    monkeypatch.setattr(r,'_profile','balanced')
    monkeypatch.setattr(r,'_has_loaded_tts',lambda:False)
    for name in ('model.bin','det.onnx','cls.onnx','rec.onnx'):
        (tmp_path/name).write_bytes(b'model')
    def factory(*a,**kw): return object()
    whisper.release(); ocr.release()
    def run():
        with r._local_model_scope(task='composite evidence'):
            whisper.acquire(factory,tmp_path,2)
            ocr.acquire(tmp_path,2,factory)
            with pytest.raises(ValueError):
                with r._local_model_scope(task='nested evidence'):
                    if failed=='whisper': whisper.acquire(factory,tmp_path,2)
                    if failed=='ocr': ocr.acquire(tmp_path,2,factory)
                    raise ValueError('nested failure')
            assert whisper.status()['cached'] and ocr.status()['cached']
            if outer_fail: raise RuntimeError('outer failure')
    try:
        if outer_fail:
            with pytest.raises(RuntimeError): run()
        else: run()
        assert whisper.status()['cached'] == (not outer_fail and failed!='whisper')
        assert ocr.status()['cached'] == (not outer_fail and failed!='ocr')
        assert not hasattr(r._local,'failed_model_caches')
    finally: whisper.release(); ocr.release()
