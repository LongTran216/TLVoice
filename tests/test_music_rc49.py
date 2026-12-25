import pytest
from vnvoice.music_arrangement import allocate, arrangement_rows
from vnvoice.music_long import plan, join_audio

@pytest.mark.parametrize('count',[1,2,3,8,20])
def test_preserve_words(count):
    text='[Verse]\none two three four five six seven eight\n[Chorus]\nnine ten\n[Outro]\neleven'
    chunks=allocate(text,[30]*count)
    assert len(chunks)==count
    assert ' '.join(' '.join(c for c in chunks if c!='[Instrumental]').split())==' '.join(text.split())
    assert all(not c.splitlines()[-1] in ('[Verse]','[Chorus]','[Outro]') for c in chunks)

@pytest.mark.parametrize('duration',[15,61,180,600])
def test_positions(duration):
    rows=arrangement_rows(plan(duration,60,2),2,'',False)
    assert rows[0]['start']==0 and rows[-1]['end']==duration
    assert all(r['lyrics']=='[Instrumental]' for r in rows)
    assert all(b['start']==a['end']-2 for a,b in zip(rows,rows[1:]))

def test_invalid_join(tmp_path):
    target=tmp_path/'old.wav';target.write_bytes(b'old')
    with pytest.raises(ValueError):join_audio([],[],target,0)
    with pytest.raises(ValueError):join_audio([target],[1,2],target,0)
    assert target.read_bytes()==b'old'
