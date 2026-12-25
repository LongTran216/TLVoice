from threading import Event
import pytest
from vnvoice.speaker_alignment import propose_splits, analyze
from vnvoice.video_tools import Cue
from vnvoice.vietnamese_alignment import AlignedWord as W
from vnvoice.speaker_diarization import SpeakerTurn as T
from vnvoice.task_runtime import TaskCancelled


def sample():
    return [Cue(0,2000,'你好！  我来了。',x=123,y=456)], [W('你好！',100,800),W('我来了。',1000,1800)], [T(0,900,'A'),T(950,2000,'B')]


def test_exact_split():
    c,w,t=sample(); p=propose_splits(c,w,t)[0]
    assert p.speakers==('A','B')
    assert ''.join(x.text for x in p.parts)==c[0].text
    assert [(x.start_ms,x.end_ms,x.speaker,x.x,x.y) for x in p.parts]==[(100,800,'',123,456),(1000,1800,'',123,456)]

@pytest.mark.parametrize('case',['locked','known','different_text','overlap','word_overlap','gap','weak','same_speaker','neighbor','short','outside','punctuation'])
def test_guard(case):
    c,w,t=sample(); locked=[]
    if case=='locked': locked=[0]
    if case=='known': c[0].speaker='A'
    if case=='different_text': c[0].text='Xin chào! Tôi đến rồi.'
    if case=='overlap': t[1]=T(850,2000,'B')
    if case=='word_overlap': w[1]=W('我来了。',700,1800)
    if case=='gap': w[0]=W('你好！',100,350)
    if case=='weak': t[1]=T(950,2000,'B',.5)
    if case=='same_speaker': t[1]=T(950,2000,'A')
    if case=='neighbor': c.append(Cue(1900,3000,'别走'))
    if case=='short': w[1]=W('我来了。',1000,1200)
    if case=='outside': w[1]=W('我来了。',1000,2100)
    if case=='punctuation': c[0].text='你好？ 我来了。'
    assert not propose_splits(c,w,t,locked)


def test_cancel():
    c,w,t=sample(); e=Event(); e.set()
    with pytest.raises(TaskCancelled): propose_splits(c,w,t,cancel=e)


def test_worker(monkeypatch):
    import vnvoice.subtitle_ai as asr
    import vnvoice.speaker_diarization as diar
    c,w,t=sample(); calls=[]; progress=[]
    def words(*a,**kw):
        calls.append('asr'); assert kw['return_words']; kw['progress'](1,1,'ASR'); return w
    def turns(*a,**kw):
        calls.append('diar'); kw['progress'](1,1,'speaker'); return t
    monkeypatch.setattr(asr,'transcribe_video',words); monkeypatch.setattr(diar,'diarize_video',turns)
    assert analyze('video',c,[],'zh','medium',5,'balanced',0,'sherpa_onnx',progress=lambda a,b,s: progress.append((a,b)))
    assert calls==['asr','diar']; assert progress==[(550,1000),(950,1000),(1000,1000)]
