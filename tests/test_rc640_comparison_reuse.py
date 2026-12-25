from itertools import product
from vnvoice import speech_verification as sv
from test_rc139_verification_cache import fake


def oracle(a,b):
    prev=[(j,j) for j in range(len(b)+1)]
    for i,c in enumerate(a,1):
        row=[(i,i)]
        for j,d in enumerate(b,1):
            row.append(min((prev[j][0]+1,prev[j][1]+1), (row[-1][0]+1,row[-1][1]+1), (prev[j-1][0]+(c!=d),prev[j-1][1])))
        prev=row
    dist,gaps=prev[-1]; deletion=(gaps+len(a)-len(b))//2
    return dict(deletions=deletion,insertions=gaps-deletion,substitutions=dist-gaps)


def test_exact_edge_reduction():
    strings=[''.join(x) for n in range(6) for x in product('ab',repeat=n)]
    for a in strings:
        for b in strings:
            assert sv.transcript_edit_profile(a,b)==oracle(a,b)


def test_long_matching_edges():
    a='x'*600+'abc'+'y'*600
    b='x'*600+'bca'+'y'*600
    assert sv.transcript_edit_profile(a,b)==dict(deletions=1,insertions=1,substitutions=0)


def test_batch_exact_pair_reuse(fake,monkeypatch):
    audio,_,counts=fake
    original=sv.compare_transcript; calls=[]
    def compare(a,b):
        calls.append((a,b)); return original(a,b)
    monkeypatch.setattr(sv,'compare_transcript',compare)
    report=sv.review_chunks(['Xin chào']*10+['Tạm biệt'],[audio]*11)
    assert len(calls)==2 and counts['calls']==1 and report['comparison_reuses']==9
    rows=report['chunks']; assert not rows[0]['review'] and rows[-1]['review']
    rows[0]['review_reasons'].append('test')
    assert 'test' not in rows[1]['review_reasons']


def test_exact_no_repeat_scan(monkeypatch):
    monkeypatch.setattr(sv,'adjacent_repeat_profile',lambda t: (_ for _ in ()).throw(AssertionError('unneeded')))
    assert not sv.compare_transcript('Xin chào','Xin chào')['review']
