from vnvoice.subtitle_repair import plan_repairs, preview_repairs
from vnvoice.video_tools import Cue
from vnvoice.production_audit import audit


def test_batch_overlap_and_end_clip():
    cues=[Cue(0,1100,'one'),Cue(1000,2000,'two'),Cue(2500,4100,'three')]
    plan=plan_repairs(cues,duration_ms=4000)
    updated=preview_repairs(cues,plan)
    assert [(r.timing.row,r.timing.end_ms) for r in plan]==[(0,1000),(2,4000)]
    assert [c.text for c in updated]==[c.text for c in cues]
    assert cues[0].end_ms==1100 and cues[2].end_ms==4100
    assert audit(updated,4000)['overlap_excess_ms']==0
    assert audit(cues,4000)['overlap_excess_ms']==100


def test_bounds_only_if_known_and_small():
    cues=[Cue(1000,4100,'one')]
    assert not plan_repairs(cues,duration_ms=0)
    assert not plan_repairs(cues,duration_ms=3800)
    assert not plan_repairs(cues,duration_ms=4000,include_bounds=False)
    assert plan_repairs(cues,duration_ms=4000)


def test_protection():
    cues=[Cue(0,1100,'one'),Cue(1000,2000,'two'),Cue(2500,4100,r'{\k20}three')]
    assert not plan_repairs(cues,{1},duration_ms=4000)
    assert not plan_repairs(cues,{0},duration_ms=4000)
    cues[2].text='three'; cues[2].karaoke=True
    assert not plan_repairs(cues,{0},duration_ms=4000)


def test_no_shortening_below_half_second():
    assert not plan_repairs([Cue(3700,4100,'one')],duration_ms=4000)
    assert not plan_repairs([Cue(0,500,'one'),Cue(400,1000,'two')])


def test_preserve_speaker_and_order():
    cues=[Cue(0,1100,'one'),Cue(1000,2000,'two')]
    cues[0].speaker='A'
    updated=preview_repairs(cues,plan_repairs(cues))
    assert updated[0].speaker=='A' and updated[0].start_ms==0
    assert not plan_repairs(list(reversed(cues)))


def test_large_overlap_not_repaired():
    assert not plan_repairs([Cue(0,1500,'one'),Cue(1000,2000,'two')])


def test_batch_gui_method_cache_and_stale_guard(tmp_path):
    import ast
    from pathlib import Path
    from types import SimpleNamespace as S
    from unittest.mock import Mock
    from vnvoice.video_tools import srt_time, parse_time
    source=tmp_path/'video.mp4';source.write_bytes(b'media')
    original=[Cue(0,1100,'one'),Cue(1000,2000,'two'),Cue(2500,4100,'three')]
    for stale in (False,True):
        cells=[Mock() for c in original]
        for item,cue in zip(cells,original):
            item.value=srt_time(cue.end_ms)
            item.text.side_effect=lambda item=item:item.value
            item.setText.side_effect=lambda value,item=item:setattr(item,'value',value)
        table=Mock();table.item.side_effect=lambda row,col:cells[row];table.blockSignals.return_value=False
        ui=S(video_source=S(text=lambda:str(source)),pro_timeline=S(canvas=S(locked=False)),_queue_active=False,queue=[],video_cues=table,video_status=Mock(),video_player=Mock(),_video_project_duration=lambda:4000,_subtitle_table_state=lambda:'state',_video_locked_speaker_rows=lambda *a:set(),_video_select_cue=Mock(),_timeline_refresh=Mock(),_video_refresh_caption_at=Mock(),_record_quality=Mock(),cache=original)
        def collect():
            if ui.cache is None:
                from dataclasses import replace
                ui.cache=[replace(c,end_ms=parse_time(cell.value)) for c,cell in zip(original,cells)]
            return ui.cache
        ui._video_collect_cues=collect
        ui._invalidate_caption_index=lambda:setattr(ui,'cache',None)
        box=Mock();box.Yes=1
        def confirm(*args):
            if stale: ui._subtitle_table_state=lambda:'changed'
            return 1
        box.question.side_effect=confirm
        tree=ast.parse((Path(__file__).parents[1]/'src/vnvoice/main.py').read_text())
        node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_repair_small_overlaps');node.decorator_list=[]
        env=dict(__package__='vnvoice',Path=Path,QMessageBox=box,srt_time=srt_time)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<method>','exec'),env)
        env[node.name](ui,True)
        box.warning.assert_not_called()
        assert [parse_time(c.value) for c in cells]==([1100,2000,4100] if stale else [1000,2000,4000])
        assert ui._timeline_refresh.call_count==(0 if stale else 1)
        assert table.blockSignals.call_count==(0 if stale else 2)
