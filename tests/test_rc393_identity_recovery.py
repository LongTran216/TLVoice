import pytest
from vnvoice.character_director import parse_story
from vnvoice.story_identity import enrich_identity
from vnvoice.character_director import Segment

@pytest.mark.parametrize('lead', ['Giọng Trương Hồng Thành bình thản: ', 'Giọng nói của Trương Hồng Thành: ', 'Mẹ hắn, Dương Linh, khẽ nói: '])
def test_explicit_identity(lead):
    name='Dương Linh' if lead.startswith('Mẹ') else 'Trương Hồng Thành'
    source=lead+'“Được rồi!”'
    rows=parse_story(source,known_names=[name]); assert ''.join(r.text for r in rows)==source
    assert next(r for r in rows if r.kind=='dialogue').speaker==name

@pytest.mark.parametrize('lead', ['Mẹ hắn nói: ', 'Giọng của người kia: ', 'Nghe giọng Trương Hồng Thành: '])
def test_no_unanchored_identity(lead):
    rows=[Segment(0,len(lead),lead,'narration'),Segment(len(lead),len(lead)+3,'“A”','dialogue',method='unknown')]
    enrich_identity(rows,{'trương hồng thành':'Trương Hồng Thành'})
    assert rows[-1].speaker=='Chưa xác định'

def test_confirmed_protected():
    lead='Giọng Trương Hồng Thành bình thản: '
    rows=[Segment(0,len(lead),lead,'narration'),Segment(len(lead),len(lead)+3,'“A”','dialogue','Lan','manual','confirmed')]
    enrich_identity(rows,{'trương hồng thành':'Trương Hồng Thành'})
    assert rows[-1].speaker=='Lan'

def test_clip_recovery(tmp_path):
    import wave
    from vnvoice.deep_gap_recovery import recover_residual
    p=tmp_path/'a.wav'
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(b'\0\0'*16000)
    with wave.open(str(p),'rb') as w:
        r=recover_residual(None,w,[(-500,500),(1100,3000)],[],'vi',{})
    assert r.deep_report['planned']==1 and r.deep_report['silent']==1 and r.deep_report['remaining_ms']==500
