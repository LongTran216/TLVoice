import pytest
from vnvoice.lyrics_alignment import align_reference, apply_reference, read_reference
from vnvoice.video_tools import Cue, write_srt, parse_srt


def cues(*texts):
    return [Cue(i*1000,(i+1)*1000,t,speaker='A') for i,t in enumerate(texts)]


def test_repeat_chorus_order():
    rows=cues('你好','啦啦','再见','啦啦')
    matches, report=align_reference(rows,['你好！','啦啦','再见','啦啦'])
    assert [(m.cue_index,m.reference_index) for m in matches]==list(enumerate(range(4)))
    assert not report['unmatched_reference']


def test_ambiguous_chorus_not_guessed():
    matches,report=align_reference(cues('啦啦'),['啦啦','啦啦'])
    assert not matches and report['unmatched_reference']==[0,1]


def test_missing_line_no_fabricated_time():
    rows=cues('第一句','第三句'); lines=['第一句','第二句','第三句']
    matches,report=align_reference(rows,lines)
    assert report['unmatched_reference']==[1]
    assert len(apply_reference(rows,lines,matches,[0,1]))==2


def test_anchored_typo_review_and_export(tmp_path):
    rows=cues('Đêm nay','Ánh sao soi đườn','Ngày mai'); lines=['Đêm nay!','Ánh sao soi đường','Ngày mai']
    matches,report=align_reference(rows,lines)
    assert [m.kind for m in matches]==['exact','review','exact']
    result=apply_reference(rows,lines,matches,[1]); assert result[1].text==lines[1] and rows[1].text!=lines[1]
    assert result[1].speaker=='A' and result[1].start_ms==1000 and result[1].end_ms==2000
    assert result[0].text==rows[0].text
    path=write_srt(result,tmp_path/'out.srt'); assert parse_srt(path.read_text(encoding='utf-8-sig'))[1].text==lines[1]


def test_conflicting_order():
    matches,report=align_reference(cues('二','一'),['一','二'])
    assert not matches and report['order_conflict']


def test_no_fuzzy_without_both_anchors():
    matches,report=align_reference(cues('Ánh sao soi đườn','Ngày mai'),['Ánh sao soi đường','Ngày mai'])
    assert len(matches)==1 and report['unmatched_cues']==[0]


def test_invalid_timing_and_selection():
    with pytest.raises(ValueError): align_reference([Cue(10,30,'a'),Cue(20,40,'b')],['a','b'])
    with pytest.raises(ValueError): apply_reference(cues('a'),['a'],[],[0])


def test_read_utf8_bom_and_limits(tmp_path):
    p=tmp_path/'lyrics.txt'; p.write_text('你好\n\n再见\n',encoding='utf-8-sig'); assert read_reference(p)==['你好','再见']
    p.write_bytes(b'\xff'); pytest.raises(UnicodeDecodeError,read_reference,p)
    p.write_text('a'*1001); pytest.raises(ValueError,read_reference,p)


def test_large_repeat_alignment():
    rows=cues(*(['唱歌']*5000)); matches,report=align_reference(rows,['唱歌']*5000)
    assert len(matches)==5000 and not report['unmatched_cues']
