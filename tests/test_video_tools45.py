import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import pytest
from vnvoice.video_tools import Cue, parse_srt, parse_time, write_srt, write_ass, render_video

def test_srt_roundtrip(tmp_path):
    cues=[Cue(0,1250,'Xin chào'),Cue(2000,4200,'Dòng 1\nDòng 2')]
    path=write_srt(cues,tmp_path/'sample.srt')
    result=parse_srt(path.read_text(encoding='utf-8-sig'))
    assert [(c.start_ms,c.end_ms,c.text) for c in result] == [(c.start_ms,c.end_ms,c.text) for c in cues]

def test_srt_validation():
    with pytest.raises(ValueError): parse_srt('1\n00:00:02,000 --> 00:00:01,000\nSai')
    with pytest.raises(ValueError): parse_time('00:99:00,000')

def test_ass_positions(tmp_path):
    path=write_ass([Cue(0,1000,'Chào {bạn}',500,800)],tmp_path/'out.ass',color='#ffcc00')
    data=path.read_text(encoding='utf-8-sig')
    assert r'\pos(500,800)' in data
    assert r'\{bạn\}' in data

def test_ass_validation(tmp_path):
    with pytest.raises(ValueError): write_ass([Cue(0,1000,'Hi',2000,900)],tmp_path/'bad.ass')
    with pytest.raises(ValueError): write_ass([],tmp_path/'bad.ass',color='red')

def test_render_missing_video(tmp_path,monkeypatch):
    import vnvoice.video_tools as vt
    monkeypatch.setattr(vt,'ffmpeg_available',lambda: True)
    with pytest.raises(FileNotFoundError): render_video('missing.mp4',str(tmp_path/'out.mp4'),narration='missing.wav')
