"""Read-only, project-local AV evidence alignment; never changes speaker labels."""
import argparse
from collections import Counter
from bisect import bisect_left, bisect_right
import json
import math
import os
from pathlib import Path
import tempfile
from .media_integrity import source_signature, source_unchanged, ensure_distinct_audio_target


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


class _AudioWindowIndex:
    """Exact half-open overlap count, including nested and unsorted cues."""
    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda r: r['start_ms'])
        self.starts = [r['start_ms'] for r in self.rows]
        self.ends = sorted(r['end_ms'] for r in self.rows)
        self.prefix = []
        for r in self.rows:
            self.prefix.append(max(r['end_ms'], self.prefix[-1] if self.prefix else 0))

    def unique_overlap(self, lo, hi):
        # Every cue ending at/before lo also starts before hi.
        if bisect_left(self.starts, hi) - bisect_right(self.ends, lo) != 1:
            return None
        return self.rows[bisect_right(self.prefix, lo)]


def temporal_support(tracks, candidate, threshold, margin):
    """Four 400 ms votes, requiring persistence and no decisive rival."""
    support=switches=0
    for offset in range(0,40,10):
        scores={k:math.fsum(x/10 for x in series[offset:offset+10])
                for k,series in tracks.items()}
        leader=max(scores,key=scores.get)
        second=max((s for k,s in scores.items() if k!=leader),default=-math.inf)
        if scores[leader]>=threshold and scores[leader]-second>=margin:
            if leader==candidate: support+=1
            else: switches+=1
    return support,switches


def fuse(audio, visual, *, threshold=1.0, margin=1.0):
    """Associate anonymous scene-local tracklets only with unambiguous audio cues.

    Raw logits are uncalibrated. Output is diagnostic, not identity or confidence.
    Both inputs must be explicitly tied to the same media timeline.
    """
    if not finite(threshold) or threshold < 0 or not finite(margin) or margin <= 0:
        raise ValueError('Invalid experimental thresholds')
    if not audio.get('source') or audio['source'] != visual.get('source'):
        raise ValueError('Media source mismatch')
    if visual.get('schema') != 4 or visual.get('cancelled') is not False:
        raise ValueError('Complete ASD report required')
    rows=audio['rows']; ids=set()
    for r in rows:
        i,a,b=r['row'],r['start_ms'],r['end_ms']
        if type(i) is not int or i<1 or i in ids or type(a) is not int or type(b) is not int or not 0<=a<b or type(r.get('locked')) is not bool or not isinstance(r.get('label'),str):
            raise ValueError('Invalid audio cue')
        ids.add(i)
    index = _AudioWindowIndex(rows)
    results=[]; counts=Counter(); last_end=-1
    # No cross-burst face identity: tracklet references are scoped to each burst.
    for b in sorted(visual['bursts'],key=lambda b:b['start_ms']):
        lo,hi=b['start_ms'],b['end_ms']
        if type(lo) is not int or type(hi) is not int or not 0<=lo<hi or lo<last_end:
            raise ValueError('Invalid or overlapping visual bursts')
        last_end=hi
        r = index.unique_overlap(lo, hi)
        item=dict(start_ms=lo,end_ms=hi,status='insufficient_evidence',row=None,tracklet=None)
        if r is None or not (r['start_ms']<=lo and r['end_ms']>=hi):
            item['status']='ambiguous_audio_window'
        else:
            item.update(row=r['row'],audio_label=r['label'],locked=r['locked'])
            frames=b.get('frames',[]); asd=b.get('asd',{})
            valid=(hi-lo==1600 and len(frames)==40 and b.get('audio_status')=='available' and all(f.get('status') in ('face_present','no_face_detected') and finite(f.get('actual_ms')) and abs(f['actual_ms']-(lo+j*40))<=10 for j,f in enumerate(frames)))
            if valid:
                face_sets=[]
                consistent=True
                for frame in frames:
                    faces=frame.get('faces',[])
                    ids=[f.get('tracklet') for f in faces]
                    if (len(ids)>8 or any(type(k) is not int or k<0 for k in ids)
                            or len(set(ids))!=len(ids)
                            or bool(ids)!=(frame['status']=='face_present')):
                        consistent=False
                        break
                    face_sets.append(set(ids))
                all_faces=set().union(*face_sets)
                if not consistent:
                    item['status']='incomplete_visual_competitors'
                elif not all_faces and asd.get('status')=='experimental_scores' and asd.get('tracks'):
                    item['status']='incomplete_visual_competitors'
                elif not all_faces:
                    item['status']='no_visible_face_audio_retained'
                elif not all(s==all_faces for s in face_sets):
                    item['status']='incomplete_visual_competitors'
                elif asd.get('status')=='experimental_scores':
                    scores={}
                    for t in asd.get('tracks',[]):
                        k=t['tracklet']; vals=t.get('raw_logits',[])
                        if type(k) is not int or k<0 or k in scores or len(vals)!=40 or not all(finite(v) for v in vals):
                            raise ValueError('Invalid ASD logits')
                        scores[k]=sum(v/40 for v in vals)
                    if scores.keys()!=all_faces:
                        item['status']='incomplete_visual_competitors'
                    else:
                        ranked=sorted(scores.items(),key=lambda kv:kv[1],reverse=True)
                        k,s=ranked[0]; rival=ranked[1][1] if len(ranked)>1 else None
                        votes,changes=temporal_support(
                            {t['tracklet']:t['raw_logits'] for t in asd['tracks']},k,threshold,margin)
                        item.update(support_blocks=votes,competing_blocks=changes)
                        if (s>=threshold and (rival is None or s-rival>=margin)
                                and votes>=3 and not changes):
                            item.update(status='experimental_association',tracklet=k,mean_logit=s,rival_logit=rival)
                        else: item['status']='ambiguous_visual_evidence'
            # Locked cues may be inspected, never edited; no writeback exists.
        counts[item['status']]+=1; results.append(item)
    return dict(schema=1,scope='read-only experimental local AV associations; not speaker identity or calibrated probability',source=audio['source'],threshold=threshold,margin=margin,counts=dict(counts),results=results)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video'); p.add_argument('audio_report'); p.add_argument('visual_report'); p.add_argument('output')
    a=p.parse_args(); output=Path(a.output); signature=source_signature(a.video)
    for path in (a.video,a.audio_report,a.visual_report): ensure_distinct_audio_target(path,output)
    audio,visual=[json.loads(Path(path).read_text(encoding='utf-8-sig')) for path in (a.audio_report,a.visual_report)]
    if audio.get('source')!=list(signature): raise ValueError('Audio report source does not match video')
    result=fuse(audio,visual)
    if not source_unchanged(a.video,signature): raise RuntimeError('Media changed during fusion')
    output.parent.mkdir(parents=True,exist_ok=True); temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=output.parent,delete=False) as f:
            temp=Path(f.name); json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)
        os.replace(temp,output)
    finally:
        if temp is not None: temp.unlink(missing_ok=True)
    print(result['counts'])

if __name__=='__main__': main()
