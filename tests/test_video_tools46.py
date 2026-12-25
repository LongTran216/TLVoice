from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import pytest
from vnvoice.video_tools import Cue,read_subtitles,write_subtitles,parse_vtt,parse_lrc,parse_ass,write_ass

@pytest.mark.parametrize('ext',['srt','vtt','lrc','ass'])
def test_import_export(tmp_path,ext):
    cues=[Cue(1000,2500,'Xin chào'),Cue(3000,5000,'Tạm biệt')]
    path=write_subtitles(cues,tmp_path/f'sub.{ext}',font_name='Arial',karaoke=False)
    loaded=read_subtitles(path)
    assert [c.start_ms for c in loaded]==[1000,3000]
    assert [c.text for c in loaded]==['Xin chào','Tạm biệt']

def test_vtt_ids_and_settings():
    cues=parse_vtt('WEBVTT\n\nintro\n00:01.000 --> 00:02.000 align:start\nHello &amp; bye\n')
    assert len(cues)==1 and cues[0].text=='Hello & bye'

def test_lrc_multiple_stamps():
    cues=parse_lrc('[00:01.00][00:02.50]Hello\n[00:04.00]Bye')
    assert [c.start_ms for c in cues]==[1000,2500,4000]

def test_karaoke_ass(tmp_path):
    p=write_ass([Cue(0,2000,'Xin chào bạn')],tmp_path/'a.ass',font_name='Segoe UI',color='#FFFFFF',highlight_color='#FFD700',karaoke=True)
    text=p.read_text(encoding='utf-8-sig')
    assert 'Segoe UI' in text and r'\k' in text and r'\pos(960,970)' in text
    assert parse_ass(text)[0].karaoke

def test_invalid_font_and_color(tmp_path):
    with pytest.raises(ValueError):write_ass([],tmp_path/'a.ass',font_name='Bad,Font')
    with pytest.raises(ValueError):write_ass([],tmp_path/'a.ass',outline_color='blue')
