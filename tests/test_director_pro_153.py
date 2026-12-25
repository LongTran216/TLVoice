from vnvoice.speaker_director_pro import auto_bind, cue_keys
from vnvoice.speaker_casting import VoiceProfile, save_casting, load_casting
from types import SimpleNamespace

def test_cast():
    profiles=[VoiceProfile('A','Thiên nam',.7),VoiceProfile('B','Thiên nam',.7),VoiceProfile('C','Thiên nữ',.2)]
    voices=[{'name':'X','tags':'nam'},{'name':'Y','tags':'male'},{'name':'Z','tags':'female'}]
    assert auto_bind(['A','B','C'],profiles,voices,{})=={'A':'X','B':'Y'}
    assert auto_bind(['A','B'],profiles,voices,{'A':'Y'})=={'A':'Y','B':'X'}

def test_keys():
    a=SimpleNamespace(start_ms=0,end_ms=100,text='a'); b=SimpleNamespace(start_ms=0,end_ms=100,text='b')
    assert cue_keys([a,b])!=cue_keys([b,a])

def test_source_change(tmp_path):
    source=tmp_path/'a.mp4';source.write_bytes(b'a')
    save_casting(source,tmp_path,[],{},cue_keys=['x'])
    assert load_casting(source,tmp_path)['cue_keys']==['x']
    source.write_bytes(b'bb');assert load_casting(source,tmp_path) is None
