"""Conservative schedule from confirmed OCR text within a user-selected fixed ROI."""
import math
from .timed_regions import region_filter, MAX_INTERVALS


def suggest_schedule(rows, roi, width, height, duration, *, max_regions=MAX_INTERVALS):
    # No assertion of tracking: use only the user's original ROI, and recognized intervals.
    x,y,w,h = map(int, roi)
    right,bottom = min(width-1,x+w),min(height-1,y+h)
    x,y = max(1,x),max(1,y)
    w,h = right-x,bottom-y
    intervals=[]
    for row in rows:
        if row.get('review') or not str(row.get('text','')).strip(): continue
        a,b = row['start_ms']/1000, min(duration,row['end_ms']/1000)
        if math.isfinite(a) and math.isfinite(b) and 0<=a<b: intervals.append((a,b))
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    if not merged: raise ValueError('Không có khoảng chữ đủ tin cậy để đề xuất vùng xóa')
    if len(merged)>max_regions: raise ValueError(f'Quá nhiều khoảng chữ; giới hạn {max_regions} khoảng, hãy chọn đoạn ngắn hơn hoặc chỉnh thủ công.')
    result=[(x,y,w,h,a,b) for a,b in merged]
    region_filter(result,width,height,duration)
    return result
