"""Context isolation and structural number checks, not a semantic model score."""
import json
from dataclasses import replace
import pytest
from vnvoice.video_tools import Cue
from vnvoice.contextual_translation import context_rows, ContextHistory
from vnvoice import smart_translation as st
from vnvoice.translation_quality import audit_translation


def timeline():
    # Old scene has exact repeat, current scene has generic relationship evidence.
    return [Cue(i*1000 + (20000 if i>=3 else 0), i*1000 + 900 + (20000 if i>=3 else 0),
                'repeat' if i in (0,10) else 'generic', speaker='A') for i in range(11)]


def test_current_relationship_before_old_exact():
    c=timeline(); rows=context_rows(c,[10],{i:'vi'+str(i) for i in range(10)})['speaker_examples']
    assert [r['id'] for r in rows]==[5,0]
    assert not rows[0].get('prior_block') and rows[1]['prior_block']
    assert [r['context_block'] for r in rows]==[1,0]


def test_same_block_exact_beats_generic():
    c=timeline(); c[3].text='repeat'
    rows=context_rows(c,[10],{i:str(i) for i in range(10)})['speaker_examples']
    assert [r['id'] for r in rows]==[3]
    assert not rows[0].get('prior_block')


def test_distant_exact_does_not_crowd_out_current_speaker():
    c=timeline(); c[1].speaker='B'; c[1].text='repeat B'; c[4].speaker='B'; c[9].speaker='B'; c[9].text='repeat B'
    rows=context_rows(c,[9,10],{i:str(i) for i in range(9)})['speaker_examples']
    assert [r['id'] for r in rows]==[4,3,1,0]
    assert [bool(r.get('prior_block')) for r in rows]==[False,False,True,True]


def test_sparse_repair_marks_actual_requested_scene_transition(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); monkeypatch.setattr(st,'limit',lambda _:0)
    c=timeline()[:6]; calls=[]
    def generate(payload,*args):
        data=json.loads(payload['contents'][0]['parts'][0]['text']); calls.append(data)
        ids=[r['id'] for r in data['lines']]
        if len(calls)==1: ids=[1,2,3,5]
        return json.dumps([{'id':i,'text':str(i)} for i in ids])
    result=st.translate(c,'zh','vi','k','m','film','',12,None,None,generate,{'film':'film'})
    assert len(calls)==2 and [x['id'] for x in calls[1]['lines']]==[0,4]
    assert calls[1]['lines'][1]['context_break']
    assert [r['context_block'] for r in calls[1]['lines']]==[0,1]
    assert all(r['context_block']==(r['id']>=3) for r in calls[1]['context_between'])
    assert result==[replace(row,text=str(i)) for i,row in enumerate(c)]


def test_web_export_marks_scene_blocks():
    c=timeline(); rows=st.export_bundle(c,'zh','vi','film','')['lines']
    assert [r['context_block'] for r in rows]==[0]*3+[1]*8


def test_gemini_snapshot_protects_source_and_metadata(monkeypatch,tmp_path):
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path)); monkeypatch.setattr(st,'limit',lambda _:0)
    c=[Cue(0,1000,'first',speaker='A'),Cue(1000,2000,'second',speaker='B')]
    original=[replace(row) for row in c]; calls=[]
    def generate(payload,*args):
        data=json.loads(payload['contents'][0]['parts'][0]['text']); calls.append(data)
        c[1].text='changed'; c[1].speaker='C'; c[1].end_ms=9000
        return json.dumps([{'id':r['id'],'text':'vi'} for r in data['lines']])
    result=st.translate(c,'zh','vi','k','m','film','',1,None,None,generate,{'film':'film'})
    assert calls[1]['lines'][0]['text']=='second'
    assert result==[replace(row,text='vi') for row in original]


@pytest.mark.parametrize('source,target', [
    ('1.5% 和 2.5','1,5 và 2,5%'),
    ('12:30:45','12:30 45'),
    ('-1.5 和 1.8','1,5 và -1,8'),
    ('1.234.5% 和 2.234.5','1,234,5 và 2,234,5%'),
    ('+2.5 和 2.9','2,5 và +2,9'),
])
def test_numeric_marker_attached_to_entire_number(source,target):
    c=Cue(0,1000,source)
    warnings=[w for item in audit_translation([c],[replace(c,text=target)],'zh','vi') for w in item['warnings']]
    assert any('Dấu số' in w for w in warnings)


@pytest.mark.parametrize('source,target', [
    ('1.5% 和 2.5','2,5 và 1,5%'),
    ('12：30：45','12:30:45'),
    ('-1.5 和 1.8','1,8 và -1,5'),
    ('＋２．５','+2,5'),
    ('1.234.567‰','1,234,567 ‰'),
])
def test_equivalent_numeric_markers(source,target):
    c=Cue(0,1000,source)
    warnings=[w for item in audit_translation([c],[replace(c,text=target)],'zh','vi') for w in item['warnings']]
    assert not any('Dấu số' in w for w in warnings)


@pytest.mark.parametrize('speaker,gap,expect',[('A',15000,False),('Chưa rõ',0,False),('Chưa rõ · Chưa xác định',0,False),('None',0,False),('A',0,True)])
def test_translation_consistency_scoped_to_known_speaker_and_scene(speaker,gap,expect):
    c=[Cue(0,1000,'你好',speaker=speaker),Cue(1000+gap,2000+gap,'你好',speaker=speaker)]
    out=[replace(c[0],text='Chào anh'),replace(c[1],text='Chào ngươi')]
    warnings=[w for item in audit_translation(c,out,'zh','vi') for w in item['warnings']]
    assert any('Cùng câu nguồn' in w for w in warnings)==expect
