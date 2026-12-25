import ast
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speaker_director_pro import cue_keys
from vnvoice.speech_timing import locked_rows

@pytest.fixture(scope='module')
def method():
    tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/main.py').read_text())
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_recognize_regions_done');node.decorator_list=[]
    return compile(ast.Module(body=[node],type_ignores=[]),'<method>','exec')

@pytest.mark.parametrize('scenario',['assigned','locked','new_lock','cancel','duplicate','invalid','rollback','multiple','changed','karaoke','inline_karaoke','wrong_source'])
def test_review_transaction(method,scenario,monkeypatch):
    cues=[Cue(0,1000,'old',speaker='A'),Cue(1000,2000,'second',speaker='B')]
    if scenario=='duplicate': cues[1]=Cue(0,1000,'new',speaker='B')
    if scenario=='karaoke': cues[0].karaoke=True
    if scenario=='inline_karaoke': cues[0].text=r'{\k20}old'
    locks={cue_keys(cues)[0]:'A'} if scenario=='locked' else {}
    values=[c.text for c in cues]
    cells=[Mock(),Mock()]
    for i,cell in enumerate(cells):
        cell.text.side_effect=lambda i=i:values[i]
        def set_text(text,i=i):
            values[i]=text
            if scenario=='rollback' and text=='new': raise ValueError('write failure')
        cell.setText.side_effect=set_text
    table=Mock();table.item.side_effect=lambda row,col:cells[row];table.blockSignals.return_value=False
    ui=S(_video_loaded_path='source',pro_timeline=S(canvas=S(locked=False)),video_cues=table,video_status=Mock(),video_player=Mock(),_video_result_source_matches=lambda *a:True,_subtitle_table_state=lambda:'state',_video_locked_speaker_rows=lambda rows,src:locked_rows(cue_keys(rows),[c.speaker for c in rows],locks),_video_collect_cues=lambda:[replace(c,text=values[i]) for i,c in enumerate(cues)],_invalidate_caption_index=Mock(),_timeline_refresh=Mock(),_video_refresh_caption_at=Mock(),_video_autosave_session=Mock())
    if scenario=='wrong_source': ui._video_loaded_path='other'
    ui._editor_snapshot=lambda: list(values)
    ui._editor_restore=lambda snapshot: values.__setitem__(slice(None),snapshot)
    box=Mock();box.Yes=1;box.No=2;box.Cancel=4
    def confirm(*a):
        if scenario=='new_lock': locks[cue_keys(cues)[0]]='A'
        if scenario=='changed': ui._subtitle_table_state=lambda:'changed'
        return 4 if scenario=='cancel' else 1
    box.question.side_effect=confirm
    # RC665 uses a shared review workspace. Simulate the same approval/cancel
    # outcomes, including changes to locks and snapshot during review.
    import sys
    dialog=Mock()
    rows_seen=[]
    def workspace(parent,source,rows,**kwargs):
        rows_seen.extend(rows)
        return dialog
    dialog.exec.side_effect=lambda: 0 if confirm()==4 else 1
    dialog.selected.side_effect=lambda: list(range(len(rows_seen)))
    monkeypatch.setitem(sys.modules,'vnvoice.review_workspace_dialog',S(SubtitleReviewWorkspace=workspace))
    env=dict(__package__='vnvoice',QMessageBox=box,QDialog=S(Accepted=1));exec(method,env)
    results=[(0,'new'),(1,'updated')] if scenario=='multiple' else [(9,'bad')] if scenario=='invalid' else [(0,'new')]
    env['_video_recognize_regions_done'](ui,results,'source','id','state',cues)
    success=scenario in ('assigned','multiple')
    assert values==(['new','updated' if scenario=='multiple' else 'second'] if success else [c.text for c in cues])
    assert ui._timeline_refresh.call_count==int(success)
    assert [c.speaker for c in ui._video_collect_cues()]==['A','B']
    assert [c.start_ms for c in ui._video_collect_cues()]==[c.start_ms for c in cues]
    if success: assert table.blockSignals.call_count==2


def test_text_change_invalidates_audio_but_preserves_identity():
    from vnvoice.dialogue_model import DialogueRecord,dubbing_fingerprint
    record=DialogueRecord('a'*32,0,1000,'old',960,970,'A')
    edited=replace(record,text='new')
    assert edited.uid==record.uid and edited.speaker==record.speaker
    assert dubbing_fingerprint([record],{'A':'voice'},())!=dubbing_fingerprint([edited],{'A':'voice'},())
