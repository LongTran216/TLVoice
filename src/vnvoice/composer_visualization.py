"""Opt-in, bounded media visualization using existing preview cache and decoder."""
import math
import subprocess
from .timeline_media import cancellable_preview, viewport_thumbnails, audio_peaks
from .long_video_composer import _verify_snapshot

MAX_ITEMS=8
MAX_AUDIO_MS=600_000
MAX_JPEG_BYTES=128*1024


def visual_plan(info):
    """First eight unique sources per track; full waveform only within budget."""
    plan=[]; remaining=MAX_AUDIO_MS
    for mode, key, pathkey in ((0,'video_details','video_paths'),(1,'audio_details','audio_paths')):
        seen=set()
        for i,(p,d) in enumerate(zip(info[pathkey],info[key])):
            path=str(p)
            if path in seen: continue
            if len(seen)>=MAX_ITEMS: break
            try: ms=round(float(d['seconds'])*1000)
            except (ValueError,TypeError,OverflowError): continue
            if ms<=0: continue
            if mode==1 and ms>remaining: continue
            seen.add(path); plan.append((mode,i,path,ms))
            if mode==1: remaining-=ms
    return plan


def collect_visuals(info, *, cancel=None):
    _verify_snapshot(info['identities'])
    def run():
        result={}; planned=visual_plan(info)
        for mode,index,path,ms in planned:
            try:
                if mode==0:
                    frames=viewport_thumbnails(path, 'composer-rc906',0,ms,1)
                    if frames:
                        data=frames[0][1]
                        if isinstance(data,bytes) and len(data)<=MAX_JPEG_BYTES and data.startswith(b'\xff\xd8'): result[(mode,path)]=data
                else:
                    peaks=audio_peaks(path,'composer-rc906',ms)
                    if len(peaks)==256 and all(math.isfinite(v) and 0<=v<=1 for v in peaks): result[(mode,path)]=tuple(peaks)
            except (OSError,RuntimeError,ValueError,subprocess.SubprocessError):
                if cancel is not None and cancel.is_set(): raise
        _verify_snapshot(info['identities'])
        return result
    return cancellable_preview(cancel,run)


def detail_plan(info, window):
    """Local source ranges intersecting viewport, bounded to 120s per audio source."""
    from .composer_timeline import boundaries, visible_indices
    start,end=map(float,window)
    if not math.isfinite(start) or not math.isfinite(end) or not 0<=start<end: return []
    result=[]; remaining=MAX_AUDIO_MS
    for mode,key,pathkey in ((0,'video_details','video_paths'),(1,'audio_details','audio_paths')):
        edges=boundaries(info[key]); seen=set()
        for i in visible_indices(edges,start,end):
            path=str(info[pathkey][i]); a=max(0,round((max(start,edges[i])-edges[i])*1000)); b=round((min(end,edges[i+1])-edges[i])*1000)
            if path in seen or b<=a: continue
            if len(seen)>=MAX_ITEMS: break
            if mode==1:
                length=min(b-a,120000,remaining)
                if length<1: break
                a+=(b-a-length)//2; b=a+length; remaining-=length
            seen.add(path); result.append((mode,path,a,b))
    return result


def uncovered_audio_ranges(path, start, end, existing):
    """Subtract the union of previously decoded waveform ranges, not thumbnails."""
    cursor=start
    for a,b in sorted((a,b) for mode,p,a,b in existing if mode==1 and p==path and a<b and a<end and b>start):
        if a>cursor: yield cursor,min(a,end)
        cursor=max(cursor,b)
        if cursor>=end: return
    if cursor<end: yield cursor,end


def incremental_detail_plan(info, window, existing=()):
    # Keep the original per-source duration and track budgets; cap fragmented
    # requests so a heavily visited viewport cannot launch dozens of decoders.
    known=set(existing)
    audio_calls=0
    for mode,path,a,b in detail_plan(info,window):
        if mode==0:
            if (mode,path,a,b) not in known: yield mode,path,a,b
            continue
        gaps=list(uncovered_audio_ranges(path,a,b,known))
        for lo,hi in sorted(gaps,key=lambda r:(-(r[1]-r[0]),r[0])):
            if audio_calls>=MAX_ITEMS: break
            audio_calls+=1
            yield mode,path,lo,hi


def collect_detail(info, window, *, cancel=None, existing=()):
    from .timeline_media import viewport_audio
    _verify_snapshot(info['identities'])
    def run():
        result={}
        known=set(existing)
        for mode,path,a,b in incremental_detail_plan(info,window,known):
            try:
                if mode==0:
                    frames=viewport_thumbnails(path,'composer-detail',a,b,1)
                    if frames and isinstance(frames[0][1],bytes) and frames[0][1].startswith(b'\xff\xd8') and len(frames[0][1])<=MAX_JPEG_BYTES:
                        result[(mode,path,a,b)]=frames[0][1]
                else:
                    peaks=viewport_audio(path,'composer-detail',a,b,512)
                    if len(peaks)==512 and all(math.isfinite(v) and 0<=v<=1 for v in peaks): result[(mode,path,a,b)]=tuple(peaks)
            except (OSError,RuntimeError,ValueError,subprocess.SubprocessError):
                if cancel is not None and cancel.is_set(): raise
        _verify_snapshot(info['identities']); return result
    return cancellable_preview(cancel,run)
