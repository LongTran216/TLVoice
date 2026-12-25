import os
import threading
from types import SimpleNamespace
import pytest
from vnvoice import story_registry, video_ocr, preview_cache
from vnvoice.character_director import parse_story
from vnvoice.video_tools import Cue


def test_story_discovery_one_scan(monkeypatch):
    old=story_registry.DiscoveryFacts.collect
    calls=[]
    def collect(rows,cancel=None):
        calls.append(1)
        return old(rows,cancel)
    monkeypatch.setattr(story_registry.DiscoveryFacts,'collect',staticmethod(collect))
    text='La Thiên nhìn lên. La Thiên nói: “Đi!”\nPhùng Lôi đáp: “Vâng!”'
    rows=parse_story(text)
    assert ''.join(r.text for r in rows)==text
    assert len(calls)==1


def test_discovery_immutable_and_cancelled():
    rows=[SimpleNamespace(kind='narration',text='La Thiên nói. La Thiên cười.')]
    facts=story_registry.DiscoveryFacts.collect(rows)
    assert facts.counts['La Thiên']==2
    with pytest.raises(TypeError): facts.counts['X']=1
    event=threading.Event();event.set()
    with pytest.raises(InterruptedError): story_registry.DiscoveryFacts.collect(rows,event)


def test_ocr_repeated_comparison_once(monkeypatch):
    original=video_ocr._similar_subtitle
    calls=[]
    def similar(a,b):
        calls.append((a,b));return original(a,b)
    monkeypatch.setattr(video_ocr,'_similar_subtitle',similar)
    rows=video_ocr.build_cues([(i,'你好世界',.99) for i in range(1000)],10,100)
    assert len(calls)==1 and rows[0]['count']==1000 and len(rows)==1


def test_hybrid_nested_unsorted_intervals():
    rows=[dict(start_ms=900,end_ms=1000,text='khác',review=False),dict(start_ms=0,end_ms=10000,text='hello world',review=False)]
    cues=[Cue(2000,3000,'hello worlx')]
    out,matched=video_ocr.hybrid_match(rows,cues)
    assert matched=={} and out[0].text=='hello worlx'
    rows[1].update(start_ms=1500,end_ms=3500)
    out,matched=video_ocr.hybrid_match(rows,cues)
    assert matched=={0:1} and out[0].text=='hello world'
    assert (out[0].start_ms,out[0].end_ms)==(2000,3000)


def test_hybrid_ambiguity_and_numeric_guard():
    cue=Cue(0,1000,'hello 123')
    rows=[dict(start_ms=0,end_ms=1000,text='hello 124',review=False),dict(start_ms=0,end_ms=1000,text='hello 123',review=False)]
    assert video_ocr.hybrid_match(rows,[cue])[1]=={0:1}
    rows.append(dict(rows[1]))
    assert video_ocr.hybrid_match(rows,[cue])[1]=={}


def test_preview_source_same_size_mtime_edit(tmp_path,monkeypatch):
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(tmp_path/'cache'))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    src=tmp_path/'media';src.write_bytes(b'a'); st=src.stat();calls=[]
    @preview_cache.persistent_preview('waveform')
    def render(path,stamp):
        calls.append(1);return [.1 if src.read_bytes()==b'a' else .2]
    assert render(src,0)==[.1] and render(src,0)==[.1]
    src.write_bytes(b'b');os.utime(src,ns=(st.st_atime_ns,st.st_mtime_ns))
    assert render(src,0)==[.2] and len(calls)==2


def test_preview_prune_preserves_unrelated_files(tmp_path,monkeypatch):
    root=tmp_path/'cache';root.mkdir();misc=root/'settings.json';misc.write_text('keep')
    monkeypatch.setenv('VNVOICE_PREVIEW_CACHE',str(root))
    monkeypatch.delenv('VNVOICE_DISABLE_PREVIEW_CACHE',raising=False)
    monkeypatch.setattr(preview_cache,'MAX_BYTES',6)
    src=tmp_path/'media';src.write_bytes(b'a')
    @preview_cache.persistent_preview('waveform')
    def render(path,stamp):return [.1]
    render(src,1);render(src,2)
    assert misc.read_text()=='keep' and len(list(root.glob('*.json')))==2


def test_speaker_word_normalization_reused(monkeypatch):
    from vnvoice import speaker_alignment as sa
    from vnvoice.vietnamese_alignment import AlignedWord as W
    from vnvoice.speaker_diarization import SpeakerTurn as T
    old=sa.dialogue_text
    calls=[]
    def normalize(text):
        calls.append(text);return old(text)
    monkeypatch.setattr(sa,'dialogue_text',normalize)
    cues=[Cue(0,2000,'你好！  我来了。')]
    words=[W('你好！',100,800),W('我来了。',1000,1800)]
    turns=[T(0,900,'A'),T(950,2000,'B')]
    parts=sa.propose_splits(cues,words,turns,punctuation=True,adaptive=True)[0]
    assert ''.join(c.text for c in parts.parts)==cues[0].text
    assert calls.count('你好！')==calls.count('我来了。')==1
