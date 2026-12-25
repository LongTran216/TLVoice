"""Bounded speech-boundary refinement, separate from text recognition.
A VAD island is supporting evidence, never proof of which words were spoken.
Long/ambiguous tails are reported rather than silently covered.
"""
from bisect import bisect_right
from dataclasses import replace
import wave
import numpy as np


def _acoustic_activity(block, threshold):
    """Require changing audio, not merely a DC offset or stuck samples."""
    v = block.astype(np.float64)
    return bool(v.size and np.std(v) >= threshold)


def _continuous_edge(block):
    """Reject a digital break even when it straddles RMS block boundaries."""
    if block is None or len(block) < 960:
        return False
    nonzero = np.flatnonzero(block)
    if not nonzero.size:
        return False
    # A 10 ms exact-zero run is ambiguous even if adjacent samples are loud.
    # This is a conservative extension guard, not a silence/speech classifier.
    if (nonzero[0] >= 160 or len(block)-1-nonzero[-1] >= 160 or
            np.any(np.diff(nonzero) > 160)):
        return False
    return all(_acoustic_activity(v, 80)
               for v in (block[k:k+320] for k in range(0,len(block),320)))


def _background_conflict(edge, flank):
    """Veto extension if stable audible outside-VAD background resembles edge.

    This is a conservative ambiguity test, not speech/noise separation. Missing
    or variable reference audio is not evidence of background.
    """
    if edge is None or flank is None or len(edge)<640 or len(flank)<1920:
        return False
    def levels(a):
        return np.array([np.std(a[k:k+320].astype(np.float64))
                         for k in range(0,len(a)-319,320)])
    ref=levels(flank); signal=levels(edge)
    floor=float(np.median(ref))
    if floor<80 or np.min(ref)<.75*floor or np.max(ref)>1.25*floor:
        return False
    ratio=float(np.median(signal))/floor
    if ratio<=1.5:
        return True
    if ratio>2.5:
        return False
    # Narrowband stationary background can change gain at a VAD edge.
    # Only veto when every complete 20 ms frame has the same dominant
    # frequency and concentrates >=90% of AC spectral power nearby.
    # Broadband or changing spectra are not evidence of matching background.
    def tone_bins(a):
        result=[]
        for k in range(0,len(a)-319,320):
            v=a[k:k+320].astype(np.float64)
            power=np.abs(np.fft.rfft((v-v.mean())*np.hanning(320)))**2
            power[0]=0
            total=power.sum()
            peak=int(np.argmax(power))
            if total<=0 or peak<2 or power[max(1,peak-1):peak+2].sum()<.90*total:
                return None
            result.append(peak)
        return result
    a,b=tone_bins(flank),tone_bins(edge)
    return bool(a and b and max(a+b)-min(a+b)<=1)


def refine_boundaries(cues, wav, speech_spans, *, cancel=None, max_tail_ms=160, max_head_ms=160, source_edges=None, trim_tails=False):
    out = list(cues)
    report = dict(onset_adjusted=0, long_onset_adjusted=0, long_onset_trim_ms=0, tail_extended=0, tail_extension_ms=0, long_tail_extended=0, long_tail_extension_ms=0, head_extended=0, head_extension_ms=0,
                  unresolved_tail_count=0, unresolved_tails=[],
                  unresolved_onset_count=0, unresolved_onsets=[],
                  source_supported_head=0, source_supported_tail=0, digital_tail_trimmed=0, digital_tail_trim_ms=0, checked_rows=0, skipped_empty=0, skipped_invalid=0,
                  skipped_karaoke=0, skipped_overlap=0, incomplete_reads=0, background_head_veto=0, background_tail_veto=0)
    # The upstream map uses absolute 16 kHz sample positions.
    from .speech_first import union
    islands = union(speech_spans or ())
    with wave.open(str(wav), 'rb') as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1,2,16000):
            return out, report
        frames = f.getnframes()
        islands = union((max(0,a),min(frames,b)) for a,b in islands)
        ends = [b for a,b in islands]
        # Chronological neighbours, independent of display order. A prefix
        # maximum also protects against a long earlier cue nesting others.
        order = sorted(range(len(out)), key=lambda i: (out[i].start_ms,out[i].end_ms,i))
        previous_end = 0
        neighbours = {}
        for k,i in enumerate(order):
            next_start = out[order[k+1]].start_ms if k+1<len(order) else frames//16
            neighbours[i] = (previous_end,next_start)
            previous_end = max(previous_end,out[i].end_ms)
        def read(a,b):
            if not 0 <= a < b <= frames: return None
            f.setpos(a); data=f.readframes(b-a)
            if len(data)!=2*(b-a):
                report['incomplete_reads']+=1
                return None
            return np.frombuffer(data,dtype='<i2')
        for i,c in enumerate(cues):
            if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy kiểm chứng biên lời thoại')
            a,b=c.start_ms*16,c.end_ms*16
            if not c.text.strip():
                report['skipped_empty']+=1; continue
            if not 0 <= a < b <= frames:
                report['skipped_invalid']+=1; continue
            if c.karaoke:
                report['skipped_karaoke']+=1; continue
            prev_ms,next_ms = neighbours[i]
            if prev_ms>c.start_ms or next_ms<c.end_ms:
                report['skipped_overlap']+=1; continue
            report['checked_rows']+=1
            reads_before=report['incomplete_reads']
            # Outer ASR segment timing is secondary evidence only. It may
            # authorize a wider PCM/VAD check, not an unconditional extension.
            source_head, source_tail = (source_edges or {}).get(i, (c.start_ms, c.end_ms))
            head_limit = max(max_head_ms, min(320, c.start_ms-source_head))
            tail_limit = max(max_tail_ms, min(320, source_tail-c.end_ms))
            # Exact zero prefix only, followed by sustained audible signal.
            head=read(a,min(b,a+1560*16))
            if head is not None:
                nz=np.flatnonzero(head)
                if nz.size:
                    first=int(nz[0]); ms=first//16
                    if 60<=ms<=1500 and c.end_ms-c.start_ms-ms>=100:
                        audible=head[first:first+960].astype(np.float64)
                        if len(audible)==960 and all(_acoustic_activity(v, 160) for v in np.split(audible,3)):
                            # For a larger correction require independent VAD support
                            # at the first nonzero sample, covering the remaining cue.
                            k=bisect_right(ends,a+first)
                            supported=False
                            if k<len(islands):
                                x,y=islands[k]
                                supported=(abs(x-(a+first))<=40*16 and
                                           x>=prev_ms*16 and y<=next_ms*16 and
                                           abs(y-b)<=80*16 and
                                           min(b,y)-max(a+first,x)>=.85*(b-a-first))
                            if ms<=550 or supported:
                                c=replace(c,start_ms=c.start_ms+ms); report['onset_adjusted']+=1
                                if ms>550:
                                    report['long_onset_adjusted']+=1
                                    report['long_onset_trim_ms']+=ms
                            else:
                                report['unresolved_onset_count']+=1
                                if len(report['unresolved_onsets'])<1000:
                                    report['unresolved_onsets'].append(dict(row=i,start_ms=c.start_ms,end_ms=c.start_ms+ms))
            a=c.start_ms*16
            # A late start can omit the first syllable. Only extend a short,
            # isolated VAD island with continuous PCM across the original edge.
            # Never undo an exact-zero prefix correction in the same pass.
            j=bisect_right(ends,a)
            if c.start_ms==cues[i].start_ms and j<len(islands):
                x,y=islands[j]
                delta=a-x
                if x<a<y and delta>=40*16:
                    new_start=(x+15)//16
                    isolated=(x>=prev_ms*16 and y<=next_ms*16 and
                              y>=b-80*16 and min(b,y)-a>=.7*(b-a))
                    block=read(x,min(b,a+320)) if isolated and delta<=head_limit*16 else None
                    active=_continuous_edge(block)
                    if active:
                        flank_start=max(prev_ms*16, islands[j-1][1] if j else 0, x-3200)
                        if _background_conflict(read(x,a), read(flank_start,x)):
                            active=False; report['background_head_veto']+=1
                    if active and new_start<c.start_ms:
                        report['head_extended']+=1
                        if delta>max_head_ms*16: report['source_supported_head']+=1
                        report['head_extension_ms']+=c.start_ms-new_start
                        c=replace(c,start_ms=new_start)
                    else:
                        report['unresolved_onset_count']+=1
                        if len(report['unresolved_onsets'])<1000:
                            report['unresolved_onsets'].append(dict(row=i,start_ms=x//16,end_ms=a//16))
            a=c.start_ms*16
            # Only one VAD island may support a tail extension. Never cross a
            # neighbour or claim a long uncovered region belongs to this cue.
            j=bisect_right(ends,b-1)
            if j<len(islands):
                x,y=islands[j]
                if x<b<y:
                    delta=(y-b)//16
                    if delta>=40:
                        next_start=next_ms*16
                        prev_end=prev_ms*16
                        isolated=(x>=prev_end and y<=next_start and x<=a+80*16 and
                                  b-max(a,x)>=.7*(b-a))
                        new_end=min(y//16,frames//16)
                        # Nonzero acoustic continuity in three adjacent blocks
                        # across the old end, no silence suggesting a new onset.
                        # Longer extensions need explicit outer ASR end agreement,
                        # not merely a large source segment containing the cue.
                        long_supported=(320*16 < y-b <= 800*16 and
                                        i in (source_edges or {}) and
                                        abs(source_tail*16-y)<=40*16 and
                                        abs(x-cues[i].start_ms*16)<=40*16 and
                                        y-b <= b-a)
                        block=read(max(a,b-320),y) if isolated and (y-b<=tail_limit*16 or long_supported) else None
                        active=_continuous_edge(block)
                        if active:
                            flank_end=min(next_start, islands[j+1][0] if j+1<len(islands) else frames, y+3200)
                            if _background_conflict(read(b,y), read(y,flank_end)):
                                active=False; report['background_tail_veto']+=1
                        if active and new_end>c.end_ms:
                            report['tail_extended']+=1; report['tail_extension_ms']+=new_end-c.end_ms
                            if y-b>max_tail_ms*16: report['source_supported_tail']+=1
                            if long_supported:
                                report['long_tail_extended']+=1
                                report['long_tail_extension_ms']+=new_end-c.end_ms
                            c=replace(c,end_ms=new_end)
                        else:
                            report['unresolved_tail_count']+=1
                            if len(report['unresolved_tails'])<1000:
                                report['unresolved_tails'].append(dict(row=i,start_ms=b//16,end_ms=(y+15)//16))
            if trim_tails and report['incomplete_reads']==reads_before:
                from .timecode_intelligence import digital_tail_end
                lo=max(c.start_ms,c.end_ms-1560); hi=c.end_ms
                if hi-lo>=180:
                    end=digital_tail_end(read(lo*16,hi*16),lo,hi,c.start_ms)
                    if end!=hi:
                        report['digital_tail_trimmed']+=1
                        report['digital_tail_trim_ms']+=hi-end
                        c=replace(c,end_ms=end)
            out[i]=c
    return out, report
