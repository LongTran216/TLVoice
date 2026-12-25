import pytest
from vnvoice.character_director import Segment
from vnvoice.story_dynamic_identity import enrich_dynamic
from vnvoice.story_unified import CharacterIndex,UNKNOWN
IDX=CharacterIndex([],{'tần dịch':'Tần Dịch'},include_anchors=False)
def rows(before,after='',speaker=UNKNOWN,method='unknown',review='pending'):
    return [Segment(0,len(before),before,'narration','Người kể chuyện','rule','confirmed'),Segment(len(before),len(before)+4,'“A.”','dialogue',speaker,method,review),Segment(len(before)+4,len(before)+4+len(after),after,'narration','Người kể chuyện','rule','confirmed')]
@pytest.mark.parametrize('before,after',[('Thiếu nữ tuyệt mỹ khẽ nói: ',''),('',' Tiên nữ khẽ mở lời.'),('Nha hoàn hỏi: ','')])
def test_direct(before,after):
    r=rows(before,after); assert len(enrich_dynamic(r,IDX))==1;assert r[1].speaker==UNKNOWN
    enrich_dynamic(r,IDX,experimental=True);assert 'chưa rõ tên' in r[1].speaker
@pytest.mark.parametrize('before,after',[('Thiếu nữ định nói: ',''),('Tần Dịch nhìn thiếu nữ nói: ',''),('Thiếu nữ nói. ',''),('','\n\nThiếu nữ nói.'),('Thiếu nữ nói: ',' Nha hoàn hỏi.')])
def test_abstain(before,after):
    r=rows(before,after);enrich_dynamic(r,IDX,experimental=True);assert r[1].speaker==UNKNOWN

def test_manual():
    r=rows('Thiếu nữ nói: ',speaker='Tần Dịch',method='manual',review='confirmed');enrich_dynamic(r,IDX,experimental=True);assert r[1].speaker=='Tần Dịch'
@pytest.mark.parametrize('before,after',[('',' Tiên nữ khẽ mở lời, ngữ khí vẫn khá bình tĩnh.'),('','\nGiọng nói của thiếu nữ tuyệt mỹ trong trẻo như ngọc.'),('Thiếu nữ tuyệt mỹ khẽ nhíu mày, dường như đang suy tư, trầm ngâm nói: ','')])
def test_descriptive(before,after):
    r=rows(before,after); enrich_dynamic(r,IDX,experimental=True);assert 'chưa rõ tên' in r[1].speaker

def test_no_global_merge():
    a=rows('Thiếu nữ nói: '); b=rows('Thiếu nữ nói: ')
    for r in b:r.start+=100;r.end+=100
    enrich_dynamic(a,IDX,experimental=True);enrich_dynamic(b,IDX,experimental=True)
    assert a[1].speaker!=b[1].speaker
