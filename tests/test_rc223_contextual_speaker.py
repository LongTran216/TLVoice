import random
from vnvoice.speaker_quality import clean_interval_indices
from vnvoice.speaker_casting import independent_turns
from vnvoice.speaker_diarization import SpeakerTurn
from vnvoice.speaker_refinement import sample_regions


def test_clean_sweep_random_equivalence():
    rng=random.Random(223)
    for _ in range(500):
        rows=[]
        for i in range(rng.randrange(1,100)):
            a=rng.randrange(0,5000); rows.append((a,a+rng.randrange(-10,900),str(rng.randrange(20))))
        expected={i for i,(a,b,k) in enumerate(rows) if b>a and not any(d>c and l!=k and max(a,c)<min(b,d) for c,d,l in rows)}
        assert clean_interval_indices(rows)==expected


def test_contiguous_short_turns_form_clean_sample():
    turns=[SpeakerTurn(0,300,'A'),SpeakerTurn(300,600,'A'),SpeakerTurn(600,900,'B'),SpeakerTurn(910,1200,'A')]
    assert independent_turns(turns)==[SpeakerTurn(0,600,'A'),SpeakerTurn(910,1200,'A'),SpeakerTurn(600,900,'B')]


def test_conflicting_short_turn_cannot_extend_sample():
    turns=[SpeakerTurn(0,300,'A'),SpeakerTurn(300,600,'A'),SpeakerTurn(350,550,'B')]
    assert independent_turns(turns)==[SpeakerTurn(0,300,'A')]


def test_refinement_matches_reference_nested_random():
    rng=random.Random(77)
    for _ in range(100):
        rows=[]
        for i in range(80):
            a=rng.randrange(0,120000);rows.append([a,a+rng.randrange(1,8000),str(rng.randrange(12))])
        expected={}
        for a,b,k in sorted(rows,key=lambda r:r[0]):
            if b-a<1800 or any(l!=k and max(a,c)<min(b,d) for c,d,l in rows):continue
            start=max(0,a+100);end=min(130000,b-100)
            if end-start<1500:continue
            size=min(3000,end-start);pos=(start+end-size)//2
            spans=expected.setdefault(k,[])
            if not any(pos<q and pos+size>p for p,q in spans):spans.append((pos,pos+size))
        expected={k:v for k,v in expected.items() if len(v)>=2}
        assert sample_regions(rows,1000,130000,limit=1000)==expected
