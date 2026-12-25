import os
import random
import threading
import numpy as np
import pytest
from vnvoice.voice_sample_quality import _best_pair
from vnvoice.voice_reference_quality import inspect_reference, reference_signature
from vnvoice.voice_scan_worker import scan_snapshot


def exhaustive(candidates):
    best = None
    for a in candidates:
        for b in candidates:
            if a[1] > b[0]: continue
            rank = (min(a[2],b[2]),a[1]-a[0]+b[1]-b[0],a[2]+b[2],b[0]-a[1],-a[0])
            if best is None or rank > best[0]: best = rank,a,b
    return [] if best is None else [(a[0],a[1]) for a in best[1:]]


def test_pair_parity():
    rng=random.Random(313)
    for _ in range(400):
        candidates=[]
        for i in range(rng.randrange(80)):
            a=rng.randrange(100); candidates.append((a,a+rng.choice([8,12,20]),rng.choice([.2,.4,.6,.8,1.])))
        assert _best_pair(candidates)==exhaustive(candidates)


@pytest.mark.parametrize('channels',[1,2])
@pytest.mark.parametrize('invalid',[False,True])
def test_signal_fast_path(tmp_path,channels,invalid):
    import soundfile as sf
    x=np.random.default_rng(313).uniform(-.5,.5,(140000,channels)).astype('float32')
    if invalid: x[3,0]=np.nan; x[120000,0]=np.inf
    p=tmp_path/'test.wav'; sf.write(p,x,16000,subtype='FLOAT')
    full=inspect_reference(p); fast=inspect_reference(p,signal_only=True)
    assert fast['invalid_samples']==full['invalid_samples']
    assert fast['peak_dbfs']==full['peak_dbfs']
    stop=threading.Event(); stop.set()
    with pytest.raises(InterruptedError): inspect_reference(p,signal_only=True,cancel=stop)


def test_reference_replacement_same_mtime(tmp_path):
    p=tmp_path/'sample.wav'; p.write_bytes(b'abc'); st=p.stat()
    old_ref=reference_signature(p); old_scan=scan_snapshot(tmp_path)[0]
    replacement=tmp_path/'new'; replacement.write_bytes(b'def'); os.utime(replacement,ns=(st.st_atime_ns,st.st_mtime_ns)); os.replace(replacement,p)
    assert reference_signature(p)!=old_ref
    assert scan_snapshot(tmp_path)[0]!=old_scan


def test_pair_rounded_sum_tie():
    import math
    rows=[(0,8,math.nextafter(.9,0)),(1,9,.9),(20,28,.8)]
    assert _best_pair(rows)==exhaustive(rows)
