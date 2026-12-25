import numpy as np
from vnvoice.unified_verification import VerificationDirector
from vnvoice.inference_director import InferenceDirector
from test_rc149_pipeline_recovery import make_pcm, run
from test_rc121_coverage import row, Model


def test_ctc_model_switch_invalidates_evidence():
    d=VerificationDirector(60, True)
    pcm=np.zeros(1600,dtype=np.float32)
    def first(*args): return (1,2)
    def second(*args): return (3,4)
    assert d.align(first,pcm,'a')==(1,2)
    assert d.align(first,pcm,'a')==(1,2)
    assert d.align(second,pcm,'a')==(3,4)
    assert d.report['ctc_calls']==2
    assert d.report['ctc_cache_hits']==1


def test_duplicate_suspicious_rows_reuse_exact_recovery(tmp_path):
    p=make_pcm(tmp_path)
    rows=[row(1,2,'原文',-1.4),row(1,2,'其他',-1.4)]
    m=Model([''])
    d=InferenceDirector(10)
    out,r=run(m,p,rows,[(16000,32000)],inference=d)
    assert out==rows
    assert m.calls==d.report['calls']==r['decode_calls']==1
    assert r['memory_hits']==1
    assert len(r['uncertain_existing'])==2


def test_different_windows_not_reused(tmp_path):
    p=make_pcm(tmp_path)
    rows=[row(1,2,'原文',-1.4),row(3,4,'其他',-1.4)]
    m=Model(['',''])
    out,r=run(m,p,rows,[(16000,32000),(48000,64000)])
    assert out==rows and m.calls==2 and r['memory_hits']==0


def test_ocr_primary_batch_and_selective_secondary():
    from vnvoice.video_ocr import verify_reader
    calls=[]
    def primary(image):
        raise AssertionError('single primary call')
    def primary_batch(images, cancel=None):
        calls.append(('primary',list(images)))
        return [('你好',.98),('世界',.4),('再见',.99)]
    primary.batch=primary_batch
    def secondary(image):
        calls.append(('secondary',image))
        return ('世界',.9)
    result=verify_reader(primary,secondary).batch([1,2,3])
    assert calls==[('primary',[1,2,3]),('secondary',2)]
    assert result==[('你好',.98),('世界',.4),('再见',.99)]


def test_ocr_primary_batch_rejects_incomplete_results():
    import pytest
    from vnvoice.video_ocr import verify_reader, BatchPageError
    def primary(image): return ('a',1.)
    primary.batch=lambda images,cancel=None: []
    with pytest.raises(BatchPageError):
        verify_reader(primary,primary).batch([1,2])
