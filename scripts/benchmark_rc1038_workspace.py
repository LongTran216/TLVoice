"""Repeated pure portrait geometry requests, same input, no Qt needed."""
import hashlib
import json
from time import perf_counter
from vnvoice import frame_preview_geometry as geo, portrait_caption as portrait

def main():
    count=0
    original=portrait.safe_horizontal_caption
    def measured(*args,**kwargs):
        nonlocal count
        count+=1
        return original(*args,**kwargs)
    portrait.safe_horizontal_caption=measured
    if hasattr(geo,'_project_portrait'): geo._project_portrait.cache_clear()
    text='Đạo hữu, xin dừng bước. Hôm nay chúng ta có việc quan trọng. '*5
    style={'font_size':54,'motion':'rise','motion_strength':70,'portrait_auto_fit':True}
    try:
        start=perf_counter()
        results=[geo.project_caption_position(960,970,(720,1280),text,style,4000) for _ in range(1000)]
        elapsed=perf_counter()-start
    finally:
        portrait.safe_horizontal_caption=original
    print(json.dumps({'requests':len(results),'safe_position_calculations':count,'elapsed_ms':round(elapsed*1000,3),'output_sha256':hashlib.sha256(json.dumps(results).encode()).hexdigest()},indent=2))

if __name__=='__main__':main()
