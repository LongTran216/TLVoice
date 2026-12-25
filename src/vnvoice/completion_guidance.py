"""Source/map/cue-bound advisory handoff from ASR to the completion workspace.

No model invocation, transcript storage, mutation, or permission to replay.
"""
import hashlib
import json

ACTIONS={
    'review_acoustic_evidence':('residual','Kiểm tra mâu thuẫn PCM/VAD trên âm thanh gốc trước khi phục hồi.'),
    'review_speech_map':('recover','Quét lại bản đồ lời nói trước khi đánh giá.'),
    'continue_verified_checkpoint':('residual','Còn lượt kiểm chứng hoãn; nghe vùng còn lại hoặc chủ động chạy tiếp với cấu hình phù hợp.'),
    'review_timecode':('timing','Kiểm tra biên lời nói và timecode trước khi nhận dạng lại.'),
    'recover_missing_regions':('recover','Còn vùng nghi thiếu; phục hồi có duyệt.'),
    'review_unresolved_regions':('residual','Nghe phần chưa phục hồi, không tự lặp chiến lược cũ.'),
    'listen_short_regions':('residual','Nghe vùng ngắn trong ngữ cảnh, không ép nhận dạng.'),
    'review_original_audio':('audit','Nghe đối chiếu nội dung gốc.'),
}
REASONS=frozenset(('speech_map_unverified','final_uncovered','short_speech_residual','micro_speech_residual',
                   'vad_pcm_conflict','timing_candidates','timing_unverified','verification_pending',
                   'partial_recovery','lexical_review','cue_acoustic_review'))

LABELS={
    'cue_no_activity':'Câu không giao vùng VAD · cần nghe',
    'cue_low_activity':'Câu ít giao vùng VAD · cần nghe',
    'timing_onset':'Kiểm tra biên đầu câu',
    'timing_tail':'Kiểm tra biên cuối câu',
    'timing_unresolved_onset':'Biên đầu chưa xác minh',
    'timing_unresolved_tail':'Biên cuối chưa xác minh',
    'residual_pcm_conflict':'Mâu thuẫn PCM/VAD · kiểm tra nguồn, không ép ASR',
    'residual_checkpoint':'Hoãn theo ngân sách · chỉ tiếp tục checkpoint phù hợp',
    'residual_alignment':'Cần xác minh timecode · không tự chèn chữ',
    'residual_partial':'Đã thử một phần · nghe hoặc đổi phương pháp',
}

def _key(stamp,cues,*,scope=False):
    data=[stamp.get(k) for k in ('schema','signature','mode','duration_ms','spans_ms')]
    if scope:data.append(stamp.get('evidence_scope'))
    data.append([(c.start_ms,c.end_ms,c.text,getattr(c,'speaker',''),bool(getattr(c,'karaoke',False))) for c in cues])
    return hashlib.sha256(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def attach_guidance(stamp,cues,quality):
    if not isinstance(stamp,dict) or stamp.get('mode')=='music_gap_scan' or not isinstance(quality,dict):
        return stamp
    code=quality.get('recommended_action')
    if not isinstance(code,str) or code not in ACTIONS:return stamp
    raw_reasons=quality.get('reason_codes',[])
    if not isinstance(raw_reasons,(list,tuple)):return stamp
    reasons=[x for x in raw_reasons if isinstance(x,str) and x in REASONS]
    if not reasons:return stamp
    targets=quality.get('review_targets') or {}
    duration=stamp.get('duration_ms')
    if type(duration) is not int or duration<=0 or not isinstance(targets,dict):return stamp
    def bounds(pair):
        if not isinstance(pair,(list,tuple)) or len(pair)!=2 or any(type(x) is not int for x in pair) or not 0<=pair[0]<pair[1]:return None
        a,b=pair[0]//16,min(duration,(pair[1]+15)//16)
        return (a,b) if 0<=a<b<=duration else None
    raw=targets.get('regions_samples',())
    if not isinstance(raw,(list,tuple)):raw=()
    pairs=sorted({p for item in raw[:256] if (p:=bounds(item)) is not None})
    typed={}
    items=targets.get('typed_regions',())
    if isinstance(items,(list,tuple)):
        for row in items[:256]:
            if not isinstance(row,dict):continue
            p=bounds([row.get('start_sample'),row.get('end_sample')])
            why=row.get('reasons')
            if p in pairs and isinstance(why,list):
                typed.setdefault(p,set()).update(k for k in why if isinstance(k,str) and k in LABELS)
    return dict(stamp,completion_guidance=dict(schema=2,key=_key(stamp,cues,scope=True),action=code,reasons=reasons,
                review_windows=[list(p) for p in pairs],review_labels=[[*p,sorted(why)] for p,why in typed.items() if why],
                review_truncated=bool(targets.get('truncated'))))

def current_guidance(stamp,cues):
    if not isinstance(stamp,dict):return None
    g=stamp.get('completion_guidance')
    if not isinstance(g,dict) or type(g.get('schema')) is not int or g.get('schema') not in (1,2) or not isinstance(g.get('action'),str) or g['action'] not in ACTIONS:return None
    reasons=g.get('reasons')
    if not isinstance(reasons,list) or not reasons or any(not isinstance(r,str) or r not in REASONS for r in reasons):return None
    try:
        if g.get('key')!=_key(stamp,cues,scope=g['schema']==2):return None
    except (ValueError,TypeError,AttributeError):return None
    pairs=g.get('review_windows',[])
    duration=stamp.get('duration_ms')
    if type(duration) is not int or duration<=0:return None
    if not isinstance(pairs,list) or len(pairs)>256 or any(not isinstance(p,list) or len(p)!=2 or
        any(type(x) is not int for x in p) or not 0<=p[0]<p[1]<=duration+1 for p in pairs):return None
    labels=g.get('review_labels',[])
    known={tuple(p) for p in pairs}
    if not isinstance(labels,list) or len(labels)>256 or any(not isinstance(v,list) or len(v)!=3
        or any(type(x) is not int for x in v[:2]) or tuple(v[:2]) not in known or not isinstance(v[2],list)
        or not v[2] or any(not isinstance(x,str) or x not in LABELS for x in v[2]) for v in labels):return None
    return dict(action=g['action'],reasons=list(reasons),review_windows=pairs,review_labels=labels,review_truncated=g.get('review_truncated') is True)

def workspace_recommendation(guidance,actions,fallback):
    if not guidance:return fallback
    key,reason=ACTIONS[guidance['action']]
    keys={a[0] for a in actions}
    # Preserve a live mixed review session and don't promise executable resume.
    if fallback[0] in ('mixed_continue','mixed_review','mixed_cancel','scan_full'):return fallback
    if guidance['action']=='review_original_audio' and 'residual' in keys and guidance.get('review_windows'):return 'residual',reason
    if key in keys:return key,reason
    if guidance['action']=='review_speech_map':return fallback
    if 'audit' in keys:return 'audit',reason
    return fallback

def review_ranges(status):
    """Every current residual (ms), chronologically, including subthreshold."""
    rows={(a,b):'Nghi thiếu lời' for a,b in status.get('gaps') or ()}
    rows.update({(a,b):'Vùng ngắn · kiểm tra biên' for a,b in status.get('short_gaps') or ()})
    guidance=status.get('recognition_guidance') or {}
    for a,b in guidance.get('review_windows',[]):
        rows.setdefault((a,b),'Bằng chứng ASR chưa xác minh')
    for a,b,kinds in guidance.get('review_labels',[]):
        label=' · '.join(LABELS[k] for k in kinds)
        old=rows.get((a,b),'')
        rows[(a,b)]=label if old in ('','Bằng chứng ASR chưa xác minh') else old+' · '+label
    for r in status.get('cue_activity',{}).get('targets',[]):
        a,b=r['start_sample']//16,(r['end_sample']+15)//16
        label=LABELS[r['reason']]
        old=rows.get((a,b),'')
        if label not in old:rows[(a,b)]=old+' · '+label if old else label
    return sorted((a,b,label) for (a,b),label in rows.items())

def audition_bounds(a,b,duration):
    """Listen with 250ms context on either side, never change cue boundaries."""
    return max(0,a-250),min(duration,b+250)
