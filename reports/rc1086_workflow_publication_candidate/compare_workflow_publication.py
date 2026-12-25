"""Replay GUI callback decisions with mocked widgets; compares exact source versions."""
import ast,json
from pathlib import Path
from unittest.mock import Mock
from dataclasses import astuple
from types import SimpleNamespace as S
from vnvoice.video_tools import Cue
from unittest.mock import patch
import logging
ROOT=Path(__file__).resolve().parent
def methods(src,names):
    tree=ast.parse(src.read_text(encoding='utf-8'))
    functions=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name in names]
    for n in functions:n.decorator_list=[]
    env=dict(__package__='vnvoice',Path=Path,QMessageBox=Mock(),QColor=Mock(),logging=logging,PROJECT_DIR=ROOT/'nonexistent-replay')
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(src),'exec'),env)
    return env
def evaluate(src):
    e=methods(src,{'_task_done','_video_translate_done','_video_dubbing_done','_video_render_done','_studio_render_done'})
    def run(label,callback,result):
        p=Mock();p._active_task_name='task';p._active_task_ticket=None
        e['_task_done'](p,result,callback)
        assert not p._task_failed.called, label
        return {'state':p._set_activity_state.call_args.args[0],'progress':p.progress_bar.setValue.call_args.args[0]}
    results={}
    u=Mock();u._video_result_source_matches.return_value=False
    results['translation_stale']=run('translation_stale',lambda r:e['_video_translate_done'](u,r,None,[(1,)],signature='old'),[])
    u=Mock()
    with patch('vnvoice.media_integrity.source_unchanged',return_value=False):
        results['dubbing_stale']=run('dubbing_stale',lambda r:e['_video_dubbing_done'](u,r,'old.mp4',(),signature='old'),'x.wav')
    c=Cue(0,1000,'hello');after=Cue(0,1000,'xin chào')
    u=Mock();u._video_loaded_path=None;u._video_collect_cues.return_value=[c];u._video_selected_row.return_value=-1
    u._auto_subtitle_export.return_value=None;u.video_cues.columnCount.return_value=3
    with patch('vnvoice.translation_quality.audit_translation',return_value=[]):
        results['translation_export_failure']=run('translation_export_failure',lambda r:e['_video_translate_done'](u,r,None,(astuple(c),),'en','vi'),[after])
    u=Mock()
    r=dict(folder='a',wav='x.wav',segments=['x','y'],srt='',mp3='',review_rows=[1],repeated_pcm=[])
    results['session_review']=run('session_review',lambda r:e['_studio_render_done'](u,'conversation',r),r)
    u=Mock()
    results['render_missing_output']=run('render_missing_output',lambda r:e['_video_render_done'](u,r),str(ROOT/'definitely_missing_output.mp4'))
    return results
old=evaluate(ROOT/'unified/VNVoice/src/vnvoice/main.py');new=evaluate(ROOT/'outcome/VNVoice/src/vnvoice/main.py')
result={'scope':'mocked GUI callback outcomes, not model/Qt benchmark','baseline':old,'candidate':new,'baseline_false_completed':sum(v['state']=='completed' for v in old.values()),'candidate_false_completed':sum(v['state']=='completed' for v in new.values())}
assert result['baseline_false_completed']==5 and result['candidate_false_completed']==0
print(json.dumps(result,indent=2))
