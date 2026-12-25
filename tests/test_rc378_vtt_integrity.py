import pytest
from vnvoice.video_tools import Cue, parse_vtt, write_vtt
from vnvoice.music_subtitles import write_timed_lyrics_vtt

@pytest.mark.parametrize('text',['<tag> & amp;','A &lt; B','x --> y','Xin chào\nTạm biệt'])
def test_plain_roundtrip(tmp_path,text):
    cues=[Cue(100,2000,text)]
    assert parse_vtt(write_vtt(cues,tmp_path/'out.vtt').read_text())==cues

@pytest.mark.parametrize('ident',['NOTE123','STYLE42','REGION1'])
def test_cue_ids(ident):
    assert parse_vtt(f'WEBVTT\n\n{ident}\n00:01.000 --> 00:02.000\nhello\n')==[Cue(1000,2000,'hello')]

@pytest.mark.parametrize('header',['WEBVTTfake','WEBVTT --> x'])
def test_invalid_header(header):
    with pytest.raises(ValueError): parse_vtt(header+'\n\n')

def test_missing_end():
    with pytest.raises(ValueError): parse_vtt('WEBVTT\n\n00:01.000 -->\nhello')

@pytest.mark.parametrize('writer',[write_vtt,lambda c,p:write_timed_lyrics_vtt(c,p,{})])
def test_atomic_failure(tmp_path,monkeypatch,writer):
    import vnvoice.video_tools as m
    target=tmp_path/'out.vtt'; target.write_text('original')
    def fail(*a): raise OSError('simulated replace failure')
    monkeypatch.setattr(m.os,'replace',fail)
    with pytest.raises(OSError): writer([Cue(0,1000,'hello')],target)
    assert target.read_text()=='original'
    assert list(tmp_path.iterdir())==[target]

@pytest.mark.parametrize('cue',[Cue(-1,100,'a'),Cue(10,10,'a'),Cue(0,100,' '),Cue(0,100,'a\n\nb')])
def test_invalid_plain_preserves_existing(tmp_path,cue):
    p=tmp_path/'a.vtt'; p.write_text('original')
    with pytest.raises(ValueError): write_vtt([cue],p)
    assert p.read_text()=='original'
