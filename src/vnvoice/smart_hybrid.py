"""RC151: conservative visual corroboration of existing ASR, never text injection."""
import math
from bisect import bisect_left
from .recognition_agreement import text_agrees
from .asr_consensus import key


class VisualIndex:
    """Index intervals once; prefix maximum retains long overlapping cues."""
    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda v: v['start_ms'])
        self.starts = [v['start_ms'] for v in self.rows]
        self.ends = []
        for v in self.rows:
            self.ends.append(max(v['end_ms'], self.ends[-1]) if self.ends else v['end_ms'])

    def overlaps(self, a, b):
        from bisect import bisect_right
        lo = bisect_right(self.ends, a)
        hi = bisect_left(self.starts, b)
        return [v for v in self.rows[lo:hi] if min(b,v['end_ms']) > max(a,v['start_ms'])]


def corroborated(row, visual):
    # Only waive weak-word retries; never waive pathological scores or silence.
    if not all(math.isfinite(getattr(row,k,float('nan'))) for k in ('avg_logprob','compression_ratio','no_speech_prob')):
        return False
    if row.avg_logprob < -.95 or row.compression_ratio > 2.4 or row.no_speech_prob > .3:
        return False
    a,b=round(row.start*1000),round(row.end*1000)
    text=key(row.text)
    if len(text)<4 or b<=a: return False
    hits=visual.overlaps(a,b) if isinstance(visual, VisualIndex) else [v for v in visual if min(b,v['end_ms'])>max(a,v['start_ms'])]
    if len(hits)!=1: return False
    v=hits[0]; x,y=v['start_ms'],v['end_ms']
    return (not v.get('review',True) and v.get('count',0)>=3 and math.isfinite(v.get('confidence',0)) and v.get('confidence',0)>=.95
            and abs(a-x)<=250 and abs(b-y)<=250 and key(v['text'])==text and text_agrees(row.text,v['text'])
            and min(b,y)-max(a,x)>=.8*max(b-a,y-x))
