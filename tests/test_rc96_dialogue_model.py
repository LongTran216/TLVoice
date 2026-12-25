import random
from pathlib import Path
from vnvoice.dialogue_model import CaptionIndex, normalize_ids, valid_id


def test_ids_repair_and_roundtrip():
    ids = normalize_ids(None, 5)
    assert len(set(ids)) == 5 and all(map(valid_id, ids))
    assert normalize_ids(list(ids), 5) == ids
    repaired = normalize_ids([ids[0], ids[0], 'bad', None, ids[4]], 5)
    assert len(set(repaired)) == 5 and repaired[0] == ids[0] and repaired[4] == ids[4]
    assert normalize_ids('bad', 2)[0] != 'b'


def test_index_edges_and_overlaps():
    index = CaptionIndex.build([(2,0,100), (1,20,30), (0,30,60), (3,100,120)])
    assert [index.at(t) for t in (-1,0,20,29,30,59,60,99,100,120)] == [-1,2,1,1,0,0,2,2,3,-1]


def test_index_matches_linear_search_randomized():
    rng = random.Random(96)
    for _ in range(40):
        intervals = [(i, a, a+rng.randrange(1,150)) for i,a in enumerate(rng.randrange(0,500) for _ in range(80))]
        index = CaptionIndex.build(intervals)
        for pos in range(-1,660):
            assert index.at(pos) == next((i for i,a,b in intervals if a<=pos<b), -1)


def test_empty_invalid_intervals():
    index = CaptionIndex.build([(0,20,20),(1,10,5),(2,-1,4)])
    assert index.at(0)==-1 and index.at(100)==-1


def test_integration_contract():
    source = (Path(__file__).parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    assert 'item.setData(Qt.UserRole + 96, new_id())' in source
    assert "'dialogue_ids': list(self._dialogue_ids())" in source
    assert "normalize_ids(data.get('dialogue_ids'), len(rows))" in source
    assert 'cue_model.dataChanged' in source and 'signal.connect(self._invalidate_caption_index)' in source
    assert 'if self._dialogue_ids() != dialogue_ids:' in source


def test_shared_records_are_immutable_and_adapters_independent():
    from vnvoice.dialogue_model import records_from_rows
    ids = normalize_ids(None, 2)
    rows = [('00:00:00,100','00:00:01,000','原文','960,970','A'),
            ('00:00:01,000','00:00:02,000','第二句','20,30','B')]
    records = records_from_rows(rows, ids)
    assert records[0].uid == ids[0] and records[0].start_ms == 100
    cue = records[0].cue(); cue.text = 'changed'
    assert records[0].cue().text == '原文'
    assert records[1].cue().speaker == 'B'
    assert records_from_rows(rows[::-1], ids[::-1])[1] == records[0]


def test_bad_record_rejected():
    import pytest
    from vnvoice.dialogue_model import records_from_rows
    with pytest.raises(ValueError): records_from_rows([['bad']], normalize_ids(None, 1))
    with pytest.raises(ValueError): records_from_rows([['bad']], ['invalid'])


def test_translation_link_preserved_only_for_known_ids_and_same_time(tmp_path):
    from dataclasses import replace
    from vnvoice.dialogue_model import records_from_rows, preserve_translation_link
    from vnvoice.cue_alignment import make_source_link, valid_source_link
    source = tmp_path/'source.mp4'; source.write_bytes(b'video')
    ids = normalize_ids(None, 2)
    rows = [('00:00:00,100','00:00:01,000','Một','960,970','A'),
            ('00:00:01,000','00:00:02,000','Hai','20,30','B')]
    records = records_from_rows(rows, ids)
    originals = [replace(r, text=t).cue() for r,t in zip(records, ('一','二'))]
    link = make_source_link(source,[r.cue() for r in records],originals,'zh')
    edited = (replace(records[1], text='Hai nhé'), records[0])
    kept = preserve_translation_link(link,source,records,edited)
    assert [c.text for c in valid_source_link(kept,source,[r.cue() for r in edited])] == ['二','一']
    assert preserve_translation_link(link,source,records,(replace(records[0],start_ms=200),)) is None
    assert preserve_translation_link(link,source,records,(replace(records[0],uid=normalize_ids(None,1)[0]),)) is None
    source.write_bytes(b'different video')
    assert preserve_translation_link(link,source,records,edited) is None


def test_dubbing_fingerprint_changes_for_dialogue_not_visual_style():
    from dataclasses import replace
    from vnvoice.dialogue_model import records_from_rows, dubbing_fingerprint
    ids = normalize_ids(None,1)
    r, = records_from_rows([('00:00:00,100','00:00:01,000','一','960,970','A')],ids)
    def key(r,voices={'A':'voice'},settings=(1.0,)):
        return dubbing_fingerprint((r,),voices,settings)
    assert key(r) == key(replace(r,x=100,y=200))
    assert key(r) != key(replace(r,text='二'))
    assert key(r) != key(replace(r,start_ms=101))
    assert key(r) != key(r,{'A':'new voice'})
    assert key(r) != key(r,settings=(1.1,))
