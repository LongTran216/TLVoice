import random
import numpy as np
from vnvoice.timeline_media import _accumulate_peaks


def test_randomized_boundary_parity():
    rng = random.Random(954)
    for _ in range(500):
        bins = rng.randint(1,4096)
        total = rng.choice([rng.randint(1,100), rng.randint(100,1000000), 10**18])
        index = rng.choice([0, rng.randrange(total), total, total+10])
        samples = [rng.randint(-32768,32767) for _ in range(rng.randint(1,300))]
        samples[0] = -32768
        expected = np.zeros(bins)
        for i,s in enumerate(samples,index):
            b=min(bins-1,i*bins//total)
            expected[b]=max(expected[b],abs(s)/32768.)
        for peaks in [np.zeros(bins), [0.]*bins]:
            assert _accumulate_peaks(peaks,np.asarray(samples,dtype='<i2').tobytes(),index,total)==index+len(samples)
            assert np.array_equal(peaks,expected)


def test_chunk_boundaries_and_overrun():
    samples=np.random.default_rng(954).integers(-32768,32768,30000,dtype=np.int16)
    for total,bins in [(25000,256),(30000,4096),(200000,512),(2,4096)]:
        expected=np.zeros(bins); actual=np.zeros(bins); index=0
        for i,s in enumerate(samples):
            b=min(bins-1,i*bins//total); expected[b]=max(expected[b],abs(int(s))/32768.)
        for start in range(0,len(samples),4096):
            index=_accumulate_peaks(actual,samples[start:start+4096].astype('<i2').tobytes(),index,total)
        assert index==len(samples) and np.array_equal(expected,actual)
