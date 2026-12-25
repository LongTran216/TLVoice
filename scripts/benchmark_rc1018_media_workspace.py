"""Synthetic A/B: deterministic paint requests, not measured Qt FPS."""
import ast
import json
import argparse
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from vnvoice.timeline_math import edit_interval, group_drag_delta, CueViewportIndex, cue_at_pixel
from vnvoice.composer_timeline import visible_waveform_buckets


def drag_calls(src):
    path=src/'vnvoice/pro_timeline.py'
    cls=next(n for n in ast.parse(path.read_text(encoding='utf-8')).body if isinstance(n,ast.ClassDef))
    node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_update_drag_at')
    ns=dict(edit_interval=edit_interval,group_drag_delta=group_drag_delta)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
    obj=NS(group_drag=None,drag=(1,100,200,100,'move',(100,200)),time=lambda x:x,
           duration=1000,snap=True,preview_timer=Mock(),update=Mock())
    obj.preview_timer.isActive.return_value=False
    for x in range(100,400): ns['_update_drag_at'](obj,x)
    return dict(repaint_requests=obj.update.call_count, final_interval=obj.drag[5])


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--baseline-src',type=Path)
    args=parser.parse_args(); src=Path(__file__).resolve().parents[1]/'src'
    result={'kind':'synthetic event/candidate counts; no Qt FPS measurement','drag_rc1018':drag_calls(src)}
    if args.baseline_src:
        result['drag_rc1017']=drag_calls(args.baseline_src)
        assert result['drag_rc1017']['final_interval']==result['drag_rc1018']['final_interval']
    # Old waveform loops over all 512 buckets before clipping; compare visible subset exactly.
    v=tuple((i%19)/19 for i in range(512)); x=-3000; w=16000; left=75; right=1075
    old=[(x+w*k/len(v),peak) for k,peak in enumerate(v)]
    new=list(visible_waveform_buckets(v,x,w,left,right))
    assert new==[p for p in old if left<=p[0]<=right]
    result['internal_source_waveform']={'old_bucket_visits':len(old),'new_bucket_visits':len(new),'visible_parity':True}
    cue=(0,100,110,'short','A'); index=CueViewportIndex([cue]); click=187.5
    old_hit=184<=click<=184+.1
    new_hit=cue_at_pixel(index,click,100,.01,184,require_text=True)==cue
    assert not old_hit and new_hit
    result['short_cue']={'actual_width_px':.1,'painted_width_px':4,'old_hit':old_hit,'new_hit':new_hit}
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
