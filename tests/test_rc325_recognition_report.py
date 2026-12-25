import ast
import json
from pathlib import Path
from vnvoice.recognition_report import recognition_diagnostics, completion_text
from vnvoice.quality_center import record, recent


def test_example_status_and_full_counters(tmp_path):
    coverage = {'acoustic_intelligence': {'vad_rescue_calls':97,'beam_counts':{'3':90,'5':32}},
                'gap_scan': {'new_spans':81,'added_seconds':37.5},
                'recall_audit': {'recovered':0,'unresolved':[{}]*217,'uncertain_existing':[],
                                 'possible_omissions':[],'omission_recovered':0,'decode_calls':5,
                                 'call_limit':120,'whisper_inference_seconds':181.6,'skipped_no_vad':[{}]*154},
                'recognition_performance': {'whisper_calls':127,'whisper_inference_seconds':6786.9,'whisper_model_loads':1,
                    'optional_inference': {'calls':5,'elapsed_seconds':181.6,'denied':0}},
                'unified_verification': {'reserved_regions':130,'stages':{'a':{'deferred':0}},'ctc_calls':0,'ctc_cache_hits':0}}
    before = json.dumps(coverage)
    d = recognition_diagnostics(coverage)
    assert completion_text(791,22,d) == 'Đã nhận dạng 791 câu thoại · 22 dòng cần kiểm tra · Xem báo cáo.'
    assert d['recall_audit']['unresolved_count']==217
    assert d['recall_audit']['skipped_no_vad_count']==154
    assert d['recognition_performance']['whisper_calls']==127
    assert d['unified_verification']['reserved_regions']==130
    assert d['acoustic_intelligence']['beam_counts']=={'3':90,'5':32}
    assert json.dumps(coverage)==before
    record(tmp_path,'ASR',None,metrics={'recognition_diagnostics':d})
    assert recent(tmp_path)[0]['metrics']['recognition_diagnostics']==d


def test_bad_optional_metrics_and_private_content():
    d=recognition_diagnostics({'recall_audit': {'unresolved':[{'text':'private transcript'}], 'recovered':float('nan'), 'possible_omissions':None}, 'recognition_performance':{'whisper_calls':True,'optional_inference':[]}, 'acoustic_intelligence': {'beam_counts':{'3':4,'private':7}}, 'unified_verification':{'stages':{'broken':None}}})
    assert 'private' not in json.dumps(d)
    assert d['recall_audit']=={'unresolved_count':1}
    assert d['recognition_performance']=={}
    json.dumps(d,allow_nan=False)
    assert recognition_diagnostics(None)=={}
    assert completion_text(12,0,{})=='Đã nhận dạng 12 câu thoại.'
    assert completion_text(12,0,d)=='Đã nhận dạng 12 câu thoại · Xem báo cáo.'


def test_damaged_history_does_not_hide_good_report(tmp_path):
    record(tmp_path,'ASR',None,metrics={'cue_count':2})
    (tmp_path/'zzz.json').write_text('['*2000+'0'+']'*2000)
    assert len(recent(tmp_path))==1


def test_gui_completion_contract():
    source = (Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    tree=ast.parse(source)
    method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_recognize_done')
    code=ast.get_source_segment(source,method)
    for phrase in ('Dò VAD bổ sung','Beam theo cụm','Inference bổ sung','Kiểm chứng:','Whisper:'):
        assert phrase not in code
    assert "metrics['recognition_diagnostics'] = diagnostics" in code
    assert 'self.video_status.setText(message)' in code
    assert 'self.video_ai_status.setText(message)' in code
    assert 'self.pro_timeline.set_track_visible(5,True)' in code
    assert 'ASR có timecode không hợp lệ' in code
    assert 'self._auto_subtitle_export' in code


def test_coverage_flags_do_not_claim_no_flags(tmp_path):
    from vnvoice.recognition_report import diagnostic_issues
    d = recognition_diagnostics({'recall_audit':{'unresolved':[{}]*3,'skipped_no_vad':[{}]}, 'gap_scan':{'status':'failed'}})
    flags = diagnostic_issues(d)
    assert all(row == 0 for row, _, _ in flags)
    assert len(flags) == 3
    record(tmp_path,'ASR',None,flags,{'recognition_diagnostics':d})
    assert recent(tmp_path,status='review')
    assert 'dòng cần kiểm tra' not in completion_text(12,0,d)


def test_invalid_stage_values_cannot_crash_completion():
    from vnvoice.stage_report import recognition_stages, stage_rows
    huge = 10**1000
    assert recognition_stages({'stage_seconds':{'prepare':huge}})=={}
    assert stage_rows({'stages':{'bad':{'seconds':1,'calls':huge}}})==[]
    data = recognition_diagnostics({'unified_verification':{'stages':{'bad':{'deferred':1e308},'valid':{'deferred':3}}},'acoustic_intelligence':{'beam_counts':{huge:1,3:2}}})
    assert data['unified_verification']['deferred']==3
    assert data['acoustic_intelligence']['beam_counts']=={'3':2}
    json.dumps(data,allow_nan=False)


def test_completion_callback_updates_both_labels_and_keeps_review(monkeypatch):
    """Execute the actual completion method without needing the Qt runtime."""
    from types import SimpleNamespace as NS
    from vnvoice.video_tools import Cue
    from vnvoice import subtitle_quality
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    method=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='_video_recognize_done')
    ns={'__name__':'vnvoice.main', '__package__':'vnvoice', 'QColor':lambda value:value}
    exec(compile(ast.Module(body=[method],type_ignores=[]),'<recognition callback>','exec'),ns)
    cues=[Cue(0,1000,'Xin chào'),Cue(1000,2000,'Tạm biệt')]
    monkeypatch.setattr(subtitle_quality,'asr_review',lambda *a,**kw:[(1,'warning','Kiểm tra câu')])
    statuses=[]; ai_statuses=[]; reports=[]; applied=[]; exported=[]; tips=[]; track=[]
    item=NS(setForeground=lambda *_:None,setToolTip=tips.append)
    noop=lambda *a,**kw:None
    editor=NS(video_source=NS(text=lambda:'video.mp4'),video_status=NS(setText=statuses.append),
              video_ai_status=NS(setText=ai_statuses.append),_editor_history=NS(clear=noop),_editor_snapshot=lambda:None,_editor_restore=noop,
              _video_project_duration=lambda:2000,_record_quality=lambda *a,**kw:reports.append((a,kw)),
              video_cues=NS(setRowCount=noop,item=lambda *a:item,selectRow=noop),
              _video_append_cue=lambda cue,**kw:applied.append(cue),_video_refresh_speaker_voices=noop,
              _timeline_refresh=noop,_video_refresh_caption_at=noop,video_player=NS(position=lambda:0),
              _auto_subtitle_export=lambda result,*a:exported.extend(result),_video_autosave_session=noop,
              pro_timeline=NS(set_track_visible=lambda *args:track.append(args)))
    coverage={'gap_scan':{'new_spans':3,'added_seconds':1.2}, 'recall_audit':{'unresolved':[{}]*2},
              'recognition_performance':{'whisper_calls':127,'whisper_inference_seconds':6786.9}}
    ns[method.name](editor,cues,coverage=coverage)
    assert statuses==ai_statuses==['Đã nhận dạng 2 câu thoại · 1 dòng cần kiểm tra · Xem báo cáo.']
    assert applied==exported==cues
    assert track==[(5,True)] and tips==['ASR · Kiểm tra câu']
    report=next(a for a,_ in reports if a[0]=='ASR')
    assert report[3]['recognition_diagnostics']['recall_audit']['unresolved_count']==2
    assert report[2]==[(1,'warning','Kiểm tra câu'),(0,'warning','2 vùng đối chứng chưa thống nhất.'),
                       (0,'warning','Bản đồ lời nói chưa có, trống hoặc không hợp lệ; kiểm tra nguồn, không kết luận đủ lời.')]
