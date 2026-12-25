import numpy as np
import pytest
from vnvoice.fusion_review import fuse
from vnvoice.video_tools import Cue
from vnvoice.voice_reference_quality import inspect_reference


def test_grouped_split_preserves_timing():
    speech=[Cue(100,2000,'我和他有过约定')]
    rows=[dict(start_ms=0,end_ms=1000,text='我和他',review=False),dict(start_ms=1000,end_ms=2100,text='有过约定',review=False)]
    cues,r=fuse(rows,speech)
    assert cues==speech and r['grouped_evidence'][0]['visual_indices']==[0,1]
    assert not r['unmatched_visual'] and not r['unmatched_speech']


def test_group_does_not_accept_changed_text():
    rows=[dict(start_ms=0,end_ms=1000,text='我和他'),dict(start_ms=1000,end_ms=2000,text='有过约定')]
    _,r=fuse(rows,[Cue(0,2000,'我和她有过约定')]); assert not r['grouped_evidence']


def test_voice_signal(tmp_path):
    sf=pytest.importorskip('soundfile'); path=tmp_path/'x.wav'
    sf.write(path,np.zeros(16000*4),16000)
    r=inspect_reference(path); assert r['quiet_fraction']==1 and r['warnings']
    sf.write(path,np.ones(16000*4)*.9999,16000)
    r=inspect_reference(path); assert r['near_clip_fraction']==1


def test_voice_good_signal(tmp_path):
    sf=pytest.importorskip('soundfile'); path=tmp_path/'x.wav'
    sf.write(path,.2*np.sin(np.arange(64000)*.13),16000)
    r=inspect_reference(path); assert not r['warnings'] and r['duration']==4


def test_bit_distance_matches_reference():
    import random
    from vnvoice.subtitle_benchmark import edit_distance
    from vnvoice.acceptance_metrics import distance
    rng=random.Random(12)
    for _ in range(200):
        a=''.join(rng.choices('中英abc',k=rng.randrange(70)))
        b=''.join(rng.choices('中英abc',k=rng.randrange(70)))
        assert edit_distance(a,b)==distance(a,b)


def test_benchmark_independent_of_segmentation():
    from vnvoice.subtitle_benchmark import compare
    r=compare([Cue(0,2000,'我和他有过约定')],[Cue(0,1000,'我和他'),Cue(1000,2000,'有过约定')])
    assert r['cer']==0 and r['prediction_cues']==2
