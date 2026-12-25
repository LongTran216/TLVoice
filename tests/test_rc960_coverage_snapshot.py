from vnvoice.recovery_coverage_index import RecoveryCoverageIndex
from vnvoice.deep_gap_recovery import residual_windows
from vnvoice.video_tools import Cue


def test_snapshot_reuses_exact_query_and_protects_return_value():
    cues=[Cue(100,200,'old')]
    index=RecoveryCoverageIndex(cues)
    regions=[[0,500]]
    first=index.residual(regions,100)
    first.clear()
    assert index.residual(regions,100)==[(0,100),(200,500)]
    assert index.cache_hits==1
    assert index.residual(regions,200)==[(200,500)]
    assert index.cache_hits==1
    index.add([Cue(250,300,'new')])
    assert index.residual(regions,100)==[(0,100),(300,500)]
    assert index.cache_hits==1


def test_snapshot_bounded_and_empty_results():
    index=RecoveryCoverageIndex([Cue(0,1000,'old')])
    assert index.residual([(0,1000)],1)==[]
    assert index.residual([(0,1000)],1)==[]
    assert index.cache_hits==1
    for i in range(300):
        index.residual([(i,i+1)],1)
    assert len(index._residual_cache)==256
    index.residual([(i*2,i*2+1) for i in range(129)],1)
    assert len(index._residual_cache)==256
    index.add([Cue(0,100,' ')])
    assert len(index._residual_cache)==256


def test_snapshot_matches_full_scan_through_rebuilds():
    cues=[Cue(i,i+80,'old') for i in range(0,10000,200)]
    index=RecoveryCoverageIndex(cues)
    for i in range(140):
        regions=[(i*41,i*41+1000),(0,250)]
        for minimum in (1,100,200):
            expected=residual_windows(regions,cues,minimum)
            assert index.residual(regions,minimum)==expected
            assert index.residual(regions,minimum)==expected
        new=Cue(i*41,i*41+20,'new')
        cues.append(new); index.add([new])
    assert index.rebuilds==2
    assert index.cache_hits==420
