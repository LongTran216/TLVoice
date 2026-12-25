from dataclasses import asdict
import pytest
from vnvoice.production_caption import presentation_cues, validate_layout
from vnvoice.autonomous import Production
from vnvoice.video_tools import Cue, write_ass, read_subtitles

POLICY=dict(width_percent=35,max_lines=2,mode='smart',punctuation=True)

def test_presentation_preserves_source(tmp_path):
    cue=Cue(0,2000,'Càng không thể uống bừa.',speaker='Nam')
    rows=presentation_cues([cue],POLICY,{},lambda t:len(t)*45)
    assert '\n' in rows[0].text
    assert ' '.join(rows[0].text.split())==cue.text
    assert rows[0].speaker==cue.speaker and rows[0].end_ms==cue.end_ms
    assert '\n' not in cue.text
    p=write_ass(rows,tmp_path/'a.ass')
    assert read_subtitles(p)[0].text==rows[0].text

@pytest.mark.parametrize('change',[{'width_percent':0},{'max_lines':5},{'mode':'invalid'},{'punctuation':'yes'}])
def test_bad_policy(change):
    with pytest.raises(ValueError): validate_layout(POLICY|change)

def test_legacy_and_roundtrip():
    c=Production('source','work',caption_layout=POLICY)
    assert Production(**asdict(c))==c
    assert validate_layout(None)=={}
