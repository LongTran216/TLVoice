import random
from pathlib import Path
from vnvoice.timeline_math import thumbnail_tiles

def test_dirty_tiles_preserve_global_geometry():
    rng = random.Random(696)
    for _ in range(5000):
        start = rng.uniform(-20000,184)
        width = rng.uniform(1,30000)
        tile = rng.uniform(72,300)
        right = rng.randrange(185,3841)
        a = rng.randrange(184,right)
        b = rng.randrange(a+1,right+1)
        full = thumbnail_tiles(start,width,184,right,tile)
        expected = [(x,w) for x,w in full if x < b and x+w > a]
        assert thumbnail_tiles(start,width,a,b,tile) == expected

def test_playhead_strip_and_label_only():
    full = thumbnail_tiles(-1000,100000,184,1920,72)
    partial = thumbnail_tiles(-1000,100000,1000,1008,72)
    assert len(full) > 20 and 1 <= len(partial) <= 2
    assert thumbnail_tiles(-1000,100000,184,100,72) == []

def test_painter_uses_dirty_bounds():
    source = (Path(__file__).parents[1]/"src/vnvoice/pro_timeline.py").read_text()
    assert "max(self.LEFT_WIDTH, dirty_left)" in source
    assert "min(self.width(), dirty_right + 1)" in source
