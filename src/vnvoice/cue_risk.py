"""Read-only cue triage. Activity between aligned words is a listening cue."""
from bisect import bisect_right
from unicodedata import normalize


def nearby_duplicates(cues):
    seen = {}
    pairs = []
    for i in sorted(range(len(cues)), key=lambda i: cues[i].start_ms):
        c = cues[i]
        key = (getattr(c, 'speaker', ''), ' '.join(normalize('NFC', c.text).casefold().split()))
        if not key[1] or c.end_ms <= c.start_ms:
            continue
        j = seen.get(key)
        if j is not None:
            prev = cues[j]
            if c.start_ms < prev.end_ms or (c.start_ms-prev.start_ms <= 2000 and
                    sum(ch.isalnum() for ch in key[1]) >= 8):
                pairs.append((j, i))
        seen[key] = i
    return pairs


def review_rows(cues, spans, groups, hints, evidence, locked):
    """Return (zero-based row, category, description, protected) without editing cues."""
    rows = []
    starts, ends, sums = [], [], [0]
    for a,b in spans or ():
        if a < 0 or b <= a or (ends and a < ends[-1]):
            raise ValueError('Bản đồ tiếng nói không hợp lệ')
        starts.append(a)
        ends.append(b)
        sums.append(sums[-1]+b-a)

    def covered(t):
        i = bisect_right(ends,t)
        return sums[i] + (max(0,t-starts[i]) if i<len(starts) else 0)

    def add(i, category, description):
        c = cues[i]
        protected = i in locked or getattr(c,'karaoke',False) or '\\k' in c.text.lower()
        rows.append((i, category, description, protected))

    for i,c in enumerate(cues):
        if not c.text.strip() or c.text.strip()=='Phụ đề mới':
            add(i,'Dòng tạm','Kiểm tra nội dung trước khi xuất')
            continue
        if c.start_ms<0 or c.end_ms<=c.start_ms:
            add(i,'Timecode','Mốc không hợp lệ')
            continue
        activity=covered(c.end_ms)-covered(c.start_ms)
        if activity>=1800 and sum(ch.isalnum() for ch in c.text)*1000<2*activity:
            add(i,'Ít chữ',f'{activity} ms hoạt động âm thanh')
        words=groups.get(i,())
        # Only exact matched word groups, and only inside the cue. Keep the
        # original long-gap threshold; flag cumulative shorter islands too.
        gaps=[]
        for x,y in zip(words,words[1:]):
            a,b=x.end_ms,y.start_ms
            if c.start_ms<=a<b<=c.end_ms and b-a>=300:
                active=covered(b)-covered(a)
                if active>=250 and active>=.7*(b-a):
                    gaps.append((active,a,b))
        long_gaps=[g for g in gaps if g[2]-g[1]>=600 and g[0]>=500]
        if long_gaps or (len(gaps)>=2 and sum(g[0] for g in gaps)>=700):
            chosen=sorted(long_gaps or gaps,key=lambda g:(-g[0],g[1]))
            detail=', '.join(f'{a}–{b} ms' for _,a,b in chosen[:3])
            add(i,'Giữa hai từ',f'{detail} · {len(chosen)} vùng có hoạt động · cần nghe lại')
        if words and starts:
            unsupported=[]; partial=[]
            for w in words:
                a,b=w.start_ms,w.end_ms
                if c.start_ms<=a<b<=c.end_ms and b-a>=100:
                    active=covered(b)-covered(a)
                    if not active: unsupported.append((a,b))
                    elif 2*active<b-a: partial.append((a,b))
            if unsupported or partial:
                detail=', '.join(f'{a}–{b} ms' for a,b in (unsupported+partial)[:3])
                add(i,'Từ/VAD',f'{len(unsupported)} từ ngoài vùng hoạt động, {len(partial)} phủ dưới 50% · {detail} · kiểm tra lời/timecode')
        if words:
            # VAD can also extend before/after aligned words inside a cue.
            for a,b in ((c.start_ms,words[0].start_ms),(words[-1].end_ms,c.end_ms)):
                if c.start_ms<=a<b<=c.end_ms and b-a>=800:
                    active=covered(b)-covered(a)
                    if active>=650 and active>=.8*(b-a):
                        add(i,'Biên từ',f'{a}–{b} ms · cần nghe lại; có thể là lệch timecode')
        kind=evidence.get(i)
        if kind in ('addition','change','unknown'):
            add(i,'Đối chứng',{'addition':'Nghi thiếu từ','change':'Khác nội dung','unknown':'Thiếu bằng chứng'}[kind])
    for j,i in nearby_duplicates(cues):
        add(i,'Gần trùng',f'Giống dòng {j+1} cùng vai · có thể là lời lặp thật')
    for n,h in hints:
        if 1<=n<=len(cues):
            add(n-1,'Văn bản',h)
    return sorted(rows, key=lambda x:(cues[x[0]].start_ms,x[0]))


def review_batch(cues, spans, duration, locked, previous, selected):
    from .subtitle_deep_review import plan_review
    # Retain all cues for overlap and context checks even when selecting one row.
    skip=set(previous) | (set(range(len(cues)))-set(selected))
    return plan_review(cues,spans,duration,locked,skip)
