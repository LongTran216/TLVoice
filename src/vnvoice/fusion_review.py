"""Conservative multimodal review: preserve both evidence streams and timing."""
from difflib import SequenceMatcher
from collections import Counter
from dataclasses import replace
import re
from bisect import bisect_right


def grouped_evidence(rows, speech, normalize):
    """Bounded exact-text evidence across differently segmented sources.

    Only contiguous, non-overlapping spans, at most four cues per side.
    Never modifies source text or timestamps.
    """
    def spans(items):
        result=[]
        for i,(a,b,t) in enumerate(items):
            text=''; end=a
            for j in range(i,min(i+4,len(items))):
                x,y,z=items[j]
                if y<=x or x<end or x-end>650 or not z: break
                text+=z; end=y
                if end-a>15000 or len(text)>512: break
                if len(text)>=2: result.append((a,end,text,tuple(range(i,j+1))))
        return result
    visual=spans([(r['start_ms'],r['end_ms'],normalize(r['text'])) for r in rows])
    audio=spans([(c.start_ms,c.end_ms,normalize(c.text)) for c in speech])
    from collections import defaultdict
    by_text=defaultdict(list)
    for v in visual: by_text[v[2]].append(v)
    candidates=[]
    for a,b,t,si in audio:
        # Repeated generic captions: bounded lookup; ambiguity is not agreement.
        vs=by_text.get(t,[])
        if len(vs)>64: continue
        for x,y,_,vi in vs:
            if len(si)==len(vi)==1: continue
            overlap=min(b,y)-max(a,x)
            if overlap<=0 or overlap/max(b-a,y-x)<.65: continue
            candidates.append(dict(speech_indices=list(si),visual_indices=list(vi),agreement=True,
                                   speech_start_ms=a,speech_end_ms=b,visual_start_ms=x,visual_end_ms=y,
                                   visual_review=any(rows[j].get('review',True) for j in vi)))
    # Reject any competing group involving the same source cue.
    sc=Counter(i for g in candidates for i in g['speech_indices'])
    vc=Counter(i for g in candidates for i in g['visual_indices'])
    return [g for g in candidates if all(sc[i]==1 for i in g['speech_indices']) and all(vc[i]==1 for i in g['visual_indices'])]


def fuse(rows, speech, *, preference='speech', normalize=None):
    if preference not in ('speech', 'visual'):
        raise ValueError('Invalid fusion preference')
    if normalize is None:
        from .video_ocr import normal as normalize
    from .video_tools import Cue
    # Normalization is pure; share results between pair and group comparisons.
    from functools import lru_cache
    normalize = lru_cache(maxsize=2048)(normalize)
    starts=[r['start_ms'] for r in rows]
    starts_ordered=all(a<=b for a,b in zip(starts,starts[1:]))
    ends=[r['end_ms'] for r in rows]
    ordered=all(a<=b for a,b in zip(ends,ends[1:]))
    links=[]
    for i,c in enumerate(speech):
        for j in range(bisect_right(ends,c.start_ms) if ordered else 0,len(rows)):
            r=rows[j]
            if starts_ordered and r['start_ms']>=c.end_ms: break
            overlap=min(c.end_ms,r['end_ms'])-max(c.start_ms,r['start_ms'])
            if overlap<=0: continue
            a,b=normalize(c.text),normalize(r['text'])
            if not a or not b: continue
            similarity=SequenceMatcher(None,a,b,autojunk=False).ratio()
            coverage=overlap/max(1,max(c.end_ms-c.start_ms,r['end_ms']-r['start_ms']))
            if coverage>=.5 and similarity>=.65:
                links.append(dict(speech_index=i,visual_index=j,similarity=similarity,coverage=coverage,
                    speech_text=c.text,visual_text=r['text'],agreement=a==b,
                    numeric_conflict=re.findall(r'\d+',a)!=re.findall(r'\d+',b),visual_review=bool(r.get('review',True))))
    left=Counter(v['speech_index'] for v in links); right=Counter(v['visual_index'] for v in links)
    for v in links:
        v['ambiguous']=left[v['speech_index']]!=1 or right[v['visual_index']]!=1
        v['review']=v['ambiguous'] or not v['agreement'] or v['visual_review']
    groups=grouped_evidence(rows,speech,normalize)
    grouped_speech={i for g in groups for i in g['speech_indices']}
    grouped_visual={j for g in groups for j in g['visual_indices']}
    # No automatic replacement of differing strings: subtitles may paraphrase speech.
    cues=list(speech) if preference=='speech' else [Cue(r['start_ms'],r['end_ms'],r['text']) for r in rows]
    return cues, {'preference':preference,'comparisons':links,'grouped_evidence':groups,
        'unmatched_speech':[i for i in range(len(speech)) if i not in left and i not in grouped_speech],
        'unmatched_visual':[j for j in range(len(rows)) if j not in right and j not in grouped_visual],
        'scope':'Review evidence only; disagreement is not proof of an error.'}


def preferred_srt_path(target, result):
    """Select the source-specific sidecar without losing the other source."""
    from pathlib import Path
    return Path(target).with_suffix('.speech.srt' if 'matches' in result and result.get('fusion_preference')!='visual' else '.display.srt')
