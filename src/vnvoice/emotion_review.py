"""Validated reusable source review; manual labels never masquerade as AI evidence."""
from copy import deepcopy
from .media_integrity import source_signature
from .emotional_dubbing import EMOTIONS

LABELS = tuple(sorted(set(EMOTIONS.values()) | {'unknown'}))

def cue_key(c):
    return [c.start_ms,c.end_ms,c.text,getattr(c,'speaker','')]

def seal(report, source, cues, language):
    return dict(report, schema=1, source_signature=list(source_signature(source)), cues=[cue_key(c) for c in cues], language=language)

def edit_label(report, index, emotion):
    if emotion not in LABELS: raise ValueError('Nhãn cảm xúc không hợp lệ')
    row=report['rows'][index]
    row.setdefault('model_emotion',row['emotion'])
    row.update(emotion=emotion, manual=True)

def reviewed_rows(report, source, cues, language, original_rows=None):
    if not isinstance(report,dict) or report.get('schema')!=1 or report.get('source_signature')!=list(source_signature(source)) or report.get('language')!=language or report.get('cues')!=[cue_key(c) for c in cues]:
        raise ValueError('Báo cáo cảm xúc không khớp nguồn, phụ đề hoặc ngôn ngữ. Hãy phân tích lại.')
    rows=report.get('rows')
    if not isinstance(rows,list) or len(rows)!=len(cues): raise ValueError('Báo cáo thiếu câu thoại')
    for i,(r,c) in enumerate(zip(rows,cues)):
        if not isinstance(r,dict) or r.get('row')!=i+1 or [r.get(k) for k in ('start_ms','end_ms','text','speaker')]!=cue_key(c) or r.get('emotion') not in LABELS: raise ValueError('Dữ liệu câu thoại không hợp lệ')
    return deepcopy([rows[i-1] for i in original_rows] if original_rows is not None else rows)
