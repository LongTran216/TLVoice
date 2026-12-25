from vnvoice.visual_frame_reader import DenseFrameReader


class Capture:
    def __init__(self, timestamps): self.ts=timestamps; self.i=0; self.ms=0
    def set(self, prop, ms):
        self.i=next((i for i,t in enumerate(self.ts) if t>=ms),len(self.ts)); return True
    def read(self):
        if self.i>=len(self.ts): return False,None
        self.ms=self.ts[self.i]; self.i+=1; return True,object()
    def get(self, prop): return self.ms


def test_dense_bursts_one_seek_each():
    r=DenseFrameReader(Capture(list(range(0,10000,40))),0,80)
    times=list(range(0,1600,80))+list(range(5000,6600,80))
    assert [r(t)[1] for t in times]==times
    assert r.stats['seeks']==2 and r.stats['decoder_reads']==78


def test_nearest_monotonic_vfr():
    r=DenseFrameReader(Capture([0,38,81,119,161,200,241]),0,80)
    assert [r(t)[1] for t in [0,80,160,240]]==[0,81,161,241]


def test_repeated_pts_rejected():
    r=DenseFrameReader(Capture([0,0,80,160]),0,80)
    assert r(0)[1]==0 and r(80)==(None,None)
    assert r.stats['rejected_timestamps']==1
    assert r(160)[1]==160


def test_low_fps_no_duplicate():
    r=DenseFrameReader(Capture([0,200,400,600]),0,80)
    assert r(0)[1]==0
    assert r(80)[1]==200 # explicit mismatch, not accepted
    assert r(160)[1]==200
    assert r(240)[1]==400 # mismatch; previously accepted 200 is not reused


def test_read_limit():
    r=DenseFrameReader(Capture(list(range(100))),0,80,max_reads=3)
    assert r(0)[1]==0 and r(80)==(None,None)
    assert r.stats['read_limit_hits']==1
