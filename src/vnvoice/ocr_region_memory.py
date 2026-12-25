"""Bounded per-source region preferences; never silently reuse across changed sources."""
import math
import hashlib
import json
from .decoded_audio_cache import source_signature


def region_key(source):
    return hashlib.sha256(json.dumps(source_signature(source),ensure_ascii=False).encode()).hexdigest()


def valid_region(values):
    try:
        if not isinstance(values, (tuple, list)) or len(values) != 4 or any(type(v) not in (int, float) for v in values): return None
        x,y,w,h=map(float,values)
        if not all(map(math.isfinite,(x,y,w,h))) or min(x,y)<0 or min(w,h)<=0 or x+w>1.0000001 or y+h>1.0000001: return None
        return x,y,min(w,1-x),min(h,1-y)
    except (ValueError,TypeError,OverflowError): return None


def lookup(settings,source):
    try:
        rows=json.loads(settings.value('ocr/region_history','[]'))
        if not isinstance(rows,list): rows=[]
        k=region_key(source)
        return next((valid_region(r[1]) for r in rows if isinstance(r,list) and len(r)==2 and r[0]==k),None)
    except (ValueError,TypeError,IndexError,OSError,RecursionError): return None


def remember(settings,source,values):
    region=valid_region(values)
    if region is None: raise ValueError('Vùng OCR không hợp lệ')
    k=region_key(source)
    try:
        rows=json.loads(settings.value('ocr/region_history','[]'))
        if not isinstance(rows,list): rows=[]
        rows=[r for r in rows if isinstance(r,list) and len(r)==2 and r[0]!=k and valid_region(r[1])]
    except (ValueError,TypeError,RecursionError): rows=[]
    settings.setValue('ocr/region_history',json.dumps([[k,region],*rows[:31]]))
