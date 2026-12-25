import random
import numpy as np
from vnvoice.timeline_math import WaveformGeometryCache, CueViewportIndex, pixel_waveform, waveform_layers
from vnvoice.timeline_media import _accumulate_peaks


def test_geometry_randomized_parity_and_reuse():
    rng = random.Random(314)
    cache = WaveformGeometryCache()
    overview = [rng.random() for _ in range(256)]
    detail = [rng.random() for _ in range(4096)]
    for _ in range(200):
        duration = 120000
        zoom = rng.choice([1, 2, 8, 64])
        offset = rng.randrange(int(duration*(1-1/zoom))+1)
        width = rng.randrange(185, 2500)
        left = 184
        region = (rng.randrange(60000), rng.randrange(60001,120000))
        scale = max(1,width-left-2)*zoom/max(1,duration)
        expected = tuple(pixel_waveform(waveform_layers(overview,detail,region,duration,zoom,offset,offset+(width-left+1)/scale),lambda t:left+(t-offset)*scale,left,width))
        args = (overview,detail,region,duration,zoom,offset,width,left)
        actual = cache.points(*args)
        assert actual == expected
        assert cache.points(*args) is actual


def test_geometry_invalidates_source_and_viewport():
    cache = WaveformGeometryCache()
    overview = [.1]*256
    detail = []
    args = (overview,detail,None,10000,1,0,800,184)
    original = cache.points(*args)
    assert cache.points([.8]*256,*args[1:]) != original
    assert cache.points(*args[:-2], 900,184) != original
    assert cache.points(overview,[.9]*100,(0,5000),10000,2,0,800,184) != original


def test_row_index_preserves_first_match():
    cues = [(9, 10, 20, 'a', ''),(2, 0, 2, 'b',''),(9, 30,40,'c','')]
    idx = CueViewportIndex(cues)
    assert idx.by_row(9) == cues[0]
    assert idx.by_row(2) == cues[1]
    assert idx.by_row(3) is None


def test_peak_accumulator_numpy_exact_chunk_parity():
    rng = np.random.default_rng(314)
    samples = rng.integers(-32768,32768,25000,dtype=np.int16)
    samples[0] = -32768
    for bins,total in [(1,100), (4096,25000),(256,100000),(4096,10)]:
        old = [0.]*bins
        new = np.zeros(bins,dtype=np.float64)
        index = 0
        for i in range(0,len(samples),113):
            raw = samples[i:i+113].astype('<i2').tobytes()
            assert _accumulate_peaks(old,raw,index,total) == _accumulate_peaks(new,raw,index,total)
            index += len(raw)//2
        assert new.tolist() == old


def test_playhead_repaint_bounds_and_merge():
    from vnvoice.timeline_math import playhead_dirty_spans
    assert playhead_dirty_spans(200,600,184,800)==((198,5),(598,5))
    assert playhead_dirty_spans(200,201,184,800)==((198,6),)
    assert playhead_dirty_spans(201,200,184,800)==((198,6),)
    assert playhead_dirty_spans(182,799,184,800)==((184,1),(797,3))
    assert playhead_dirty_spans(300,300,184,800)==()
    assert playhead_dirty_spans(10,900,184,800)==()
    assert playhead_dirty_spans(200,300,184,183)==()
