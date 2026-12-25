import re
import pytest
from vnvoice.portrait_caption import portrait_wrap
from vnvoice.frame_preview_geometry import project_caption_position
from vnvoice.video_tools import Cue, write_ass, karaoke_word_durations

TEXT='Một câu thoại dài cần được xuống dòng phù hợp với màn hình dọc.'
@pytest.mark.parametrize('surface',['none','neon','depth','halo','ink'])
def test_shared_wrap(tmp_path,surface):
    style=dict(font_size=54,surface=surface,motion='spring')
    text=portrait_wrap(TEXT,style,2000)
    assert '\n' in text and text.split()==TEXT.split()
    assert portrait_wrap(text,style,2000)==text
    ass=write_ass([Cue(0,2000,TEXT,960,970)],tmp_path/'a.ass',portrait=True,**style).read_text(encoding='utf-8-sig')
    assert text.replace('\n',r'\N') in ass
    x,y=project_caption_position(960,970,(720,1280),TEXT,style,2000)
    assert rf'\pos({round(x*608)},{round(y*1080)})' in ass

def test_karaoke_preserved(tmp_path):
    a=write_ass([Cue(0,2000,TEXT)],tmp_path/'a.ass',portrait=True,karaoke=True).read_text(encoding='utf-8-sig')
    assert list(map(int,re.findall(r'\\k(\d+)',a)))==karaoke_word_durations(TEXT,2000)
    assert r'\N' in a

def test_landscape_unchanged(tmp_path):
    a=write_ass([Cue(0,2000,TEXT)],tmp_path/'a.ass').read_text(encoding='utf-8-sig')
    assert TEXT in a

def test_long_tokens_and_explicit_breaks():
    t='超長文字'*100+'\n\n'+TEXT
    assert portrait_wrap(t).split()==t.split()
    assert '\n\n' in portrait_wrap(t)
