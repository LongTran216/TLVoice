"""Validated, bounded FFmpeg region schedules (seconds in source time)."""
import math

MAX_INTERVALS = 2048
MAX_FILTER_RUNS = 128
MAX_FILTER_LENGTH = 240000

def parse_regions(text):
    rows=[]
    keys=[]
    for line in text.splitlines():
        if not line.strip(): continue
        fields=[v.strip() for v in line.split(',')]
        if fields[0].lower() == 'key':
            if len(fields)!=6: raise ValueError('Key: key,giây,x,y,rộng,cao')
            keys.append((float(fields[1]),*map(int,fields[2:])))
            if len(keys)>33: raise ValueError('Tối đa 33 mốc keyframe')
        else:
            if len(fields)!=6: raise ValueError('Mỗi dòng: x,y,rộng,cao,bắt đầu,kết thúc')
            rows.append((*map(int,fields[:4]),*map(float,fields[4:])))
    if keys:
        if rows: raise ValueError('Không trộn lịch vùng và keyframe trong cùng một lịch')
        if len(keys)<2: raise ValueError('Cần ít nhất hai mốc keyframe')
        for first,last in zip(keys,keys[1:]):
            if not all(math.isfinite(t) for t in (first[0],last[0])) or not 0<=first[0]<last[0]:
                raise ValueError('Keyframe phải tăng dần theo thời gian')
            rows.append((*first[1:],first[0],last[0]))
    if not 1<=len(rows)<=MAX_INTERVALS: raise ValueError(f'Cần 1–{MAX_INTERVALS} khoảng xử lý')
    return rows

def region_filter(rows,width,height,duration=0,offset=0):
    if not 1<=len(rows)<=MAX_INTERVALS: raise ValueError(f'Cần 1–{MAX_INTERVALS} khoảng xử lý')
    for x,y,w,h,start,end in rows:
        if any(type(v) is not int for v in (x,y,w,h)) or min(x,y)<1 or min(w,h)<2 or x+w>=width or y+h>=height:
            raise ValueError('Vùng phải nằm trong khung hình, cách biên ít nhất 1 pixel')
        if not all(math.isfinite(v) for v in (start,end,offset)) or not 0<=start<end or (duration>0 and end>duration+.001):
            raise ValueError('Khoảng thời gian không hợp lệ')
    # Preserve ordering between distinct regions, consolidate repeated identical ROIs.
    # Only consolidate consecutive equal ROIs to preserve overlapping filter order.
    runs=[]
    for x,y,w,h,start,end in rows:
        key=(x,y,w,h)
        if runs and runs[-1][0] == key: runs[-1][1].append((start,end))
        else: runs.append((key,[(start,end)]))
    if len(runs)>MAX_FILTER_RUNS:
        raise ValueError(f'Tối đa {MAX_FILTER_RUNS} nhóm vùng liên tiếp; hãy chia video thành đoạn')
    filters=[]
    for (x,y,w,h), intervals in runs:
        merged=[]
        for start,end in sorted(intervals):
            if merged and start <= merged[-1][1]:
                merged[-1]=(merged[-1][0],max(end,merged[-1][1]))
            else: merged.append((start,end))
        terms = [f'gte(t,{a-offset:.6f})*lt(t,{b-offset:.6f})' for a,b in merged]
        # Balance the expression tree to avoid FFmpeg parser recursion limits.
        while len(terms)>1:
            terms = [f'({terms[i]}+{terms[i+1]})' if i+1<len(terms) else terms[i] for i in range(0,len(terms),2)]
        expr = terms[0]
        filters.append(f"delogo=x={x}:y={y}:w={w}:h={h}:show=0:enable='{expr}'")
    result = ','.join(filters)
    if len(result)>MAX_FILTER_LENGTH:
        raise ValueError('Lịch vùng quá phức tạp; hãy chia video thành đoạn')
    return result


def interpolate_regions(first, last, *, step=0.5):
    """Approximate manual moving ROI with bounded, non-overlapping stepped regions.

    Input rows are (x,y,w,h,start,end); interpolate from the start of first
    to the start of last. The last row itself is not included.
    """
    a,b=float(first[4]),float(last[4])
    if not all(math.isfinite(v) for v in (a,b,step)) or not 0<=a<b or step<0.1:
        raise ValueError('Hai mốc phải tăng dần; bước tối thiểu 0,1 giây')
    count=math.ceil((b-a)/step)
    if count>MAX_FILTER_RUNS-1: raise ValueError('Quá nhiều vùng nội suy; tăng bước thời gian')
    rows=[]
    for i in range(count):
        t=a+(b-a)*i/count; end=a+(b-a)*(i+1)/count
        fraction=i/count
        roi=tuple(round(x+(y-x)*fraction) for x,y in zip(first[:4],last[:4]))
        rows.append((*roi,t,end))
    return rows
