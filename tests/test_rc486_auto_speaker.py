from vnvoice.speaker_auto_review import candidates
from test_rc482_acoustic_fusion import fixture
from vnvoice.speaker_acoustic_fusion import propose

def test_auto_known():
    r,rev,a,read,extract=fixture()
    for row in r['rows']:row.update(label='C',group='other')
    ids=candidates(r,[1,2,3,4]);assert ids==[5]
    assert propose(r,rev,a,read,extract,selected_rows=ids)['results'][0]['identity']=='A'

def test_priority():
    r,*_=fixture()
    for row in r['rows']:row.update(label='C',group='other')
    r['rows'][4]['reason']='identity_rival'
    assert candidates(r,limit=1)==[5]

def test_exclusions():
    r,*_=fixture();r['rows'][0].update(label='C',locked=True);r['rows'][1].update(label='C',end_ms=4500);r['rows'][2].update(label='C',end_ms=8500);r['rows'][3].update(label='C');r['rows'][4].update(label='C')
    assert candidates(r)==[5]

def test_round_robin():
    r,*_=fixture()
    for row in r['rows']:row.update(label='A',group='other')
    r['rows'][4]['label']='B'
    assert candidates(r,limit=2)==[1,5]
    assert candidates(r,limit=0)==[]
