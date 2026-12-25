from types import SimpleNamespace as S
import pytest
from vnvoice.music_subtitles import write_timed_lyrics_vtt,write_enhanced_lrc,native_word_evidence
from vnvoice.video_tools import Cue,parse_vtt

def test_millisecond_markers_and_exact_cue_bounds(tmp_path):
    cue=Cue(1001,2003,'啦啦'); evidence={0:[(1101,1104,'啦'),(1105,1902,'啦')]}
    p=write_timed_lyrics_vtt([cue],tmp_path/'a.vtt',evidence)
    assert '<00:00:01.101>啦<00:00:01.105>啦' in p.read_text()
    assert parse_vtt(p.read_text())==[cue]
    assert '<' not in write_enhanced_lrc([cue],tmp_path/'a.lrc',evidence).read_text()

def test_native_subcentisecond_evidence():
    assert native_word_evidence(Cue(1000,2000,'ab'),[S(start=1.001,end=1.003,probability=.9,word='a'),S(start=1.004,end=1.1,probability=.9,word='b')])

def test_boundary_and_escaping(tmp_path):
    cues=[Cue(0,1000,'a & b'),Cue(2000,3000,'<tag>')]
    evidence={0:[(0,100,'a'),(200,300,'&'),(400,1000,'b')]}
    text=write_timed_lyrics_vtt(cues,tmp_path/'a.vtt',evidence).read_text()
    assert '<00:00:00.000>' not in text and '<00:00:01.000>' not in text
    assert '&amp;' in text and '&lt;tag&gt;' in text
    assert parse_vtt(text)==cues

@pytest.mark.parametrize('bad',[[(100,300,'a'),(200,400,'b')],[(100,200,'x'),(300,400,'b')],[(100,200,'a')],[(100,200,'a'),(300,1001,'b')],[(100,200,'a'),(300,400,None)]])
def test_invalid_evidence_plain_fallback(tmp_path,bad):
    cue=Cue(0,1000,'ab')
    text=write_timed_lyrics_vtt([cue],tmp_path/'a.vtt',{0:bad}).read_text()
    assert '<' not in text and parse_vtt(text)==[cue]
