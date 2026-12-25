import random
from vnvoice.recovery_coverage_index import RecoveryCoverageIndex
from vnvoice.deep_gap_recovery import residual_windows
from vnvoice.video_tools import Cue


def test_incremental_matches_full_scan():
    rng=random.Random(918)
    cues=[Cue(i,i+40,'old') for i in range(0,10000,100)]
    cues += [Cue(200,900,'Phụ đề mới'), Cue(100,500,' ')]
    index=RecoveryCoverageIndex(cues)
    for i in range(180):
        a=rng.randrange(10000); b=a+rng.randrange(1,500)
        new=[Cue(a,b,'new')]; cues.extend(new); index.add(new)
        regions=[(rng.randrange(9000),rng.randrange(9000,11000)),(a,b)]
        for minimum in (1,100,200):
            assert index.residual(regions,minimum)==residual_windows(regions,cues,minimum)
    assert index.rebuilds==2


def test_boundary_and_placeholder():
    cues=[Cue(100,200,'Phụ đề mới'),Cue(300,400,'real'),Cue(450,500,'real')]
    index=RecoveryCoverageIndex(cues)
    assert index.residual([(100,600)],100)==[(100,300),(500,600)]
    index.add([Cue(100,150,'new')])
    assert index.residual([(100,600)],100)==[(150,300),(500,600)]
