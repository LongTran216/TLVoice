"""Source-cycle and narration timeline geometry (no media decoding)."""
import math
from bisect import bisect_right


def boundaries(details):
    result=[0.0]
    for detail in details:
        seconds=float(detail['seconds'])
        if not math.isfinite(seconds) or seconds<=0: raise ValueError('Invalid duration')
        end=result[-1]+seconds
        if not math.isfinite(end) or end<=result[-1]: raise ValueError('Invalid cumulative duration')
        result.append(end)
    return tuple(result)


def locate(edges, seconds):
    if len(edges)<2 or not math.isfinite(seconds) or not 0<=seconds<edges[-1]: return None
    return bisect_right(edges,seconds)-1


def cursor(edges, paths, path, position_ms):
    # Repeated filenames have ambiguous occurrence; don't claim a position.
    if len(paths)!=len(edges)-1 or paths.count(path)!=1: return None
    i=paths.index(path)
    return edges[i]+min(edges[i+1]-edges[i],max(0,position_ms/1000))


def seek_target(edges, seconds):
    index=locate(edges,seconds)
    if index is None: return None
    return index, max(0,min(round((seconds-edges[index])*1000),2147483647))


class TimelineViewport:
    """Bounded time window; zoom preserves the time under the pointer."""
    def __init__(self):
        self.zoom=1.0
        self.offset=0.0

    def reset(self):
        self.zoom=1.0
        self.offset=0.0

    def window(self,total):
        span=total/self.zoom
        self.offset=max(0.0,min(self.offset,total-span))
        return self.offset,span

    def scale(self,total,factor,anchor=.5):
        if not math.isfinite(total) or total<=0 or not math.isfinite(factor) or factor<=0: return
        anchor=max(0.0,min(1.0,anchor))
        start,span=self.window(total)
        point=start+anchor*span
        self.zoom=max(1.0,min(64.0,self.zoom*factor))
        self.offset=point-anchor*total/self.zoom
        self.window(total)

    def scroll(self,total,fraction):
        start,span=self.window(total)
        self.offset=start+span*fraction
        self.window(total)

    def reveal(self,total,seconds):
        start,span=self.window(total)
        if seconds<start or seconds>start+span:
            self.offset=seconds-span/2
            self.window(total)


def visible_indices(edges,start,end):
    """Only blocks intersecting the viewport, excluding exact right boundary."""
    from bisect import bisect_left
    return range(max(0,bisect_right(edges,start)-1),min(len(edges)-1,bisect_left(edges,end)))


def visible_waveform_buckets(values, x, width, left, right, *, bucket_width=None):
    """Keep the original peak bucket grid; skip offscreen buckets before max()."""
    n = len(values)
    if not n or width <= 0 or right < left:
        return
    step = max(1, int(n/max(1, width if bucket_width is None else bucket_width)))
    count = (n+step-1)//step
    def position(i):
        return x+width*(i*step)/n
    def bound(target, inclusive):
        lo, hi = 0, count
        while lo < hi:
            mid = (lo+hi)//2
            px = position(mid)
            if px < target or (inclusive and px == target):
                lo = mid+1
            else:
                hi = mid
        return lo
    for i in range(bound(left, False), bound(right, True)):
        k = i*step
        yield position(i), max(values[k:k+step])


def cursor_repaint_regions(old, new, start, span, left, width):
    """Conservative rectangles for old/new cursor, clipped to content, per track."""
    if span <= 0 or width <= 0:
        return ()
    regions = []
    for active in (old, new):
        if active is None:
            continue
        mode, seconds = active
        x = left+width*(seconds-start)/span
        a = max(left, math.floor(x)-2)
        b = min(left+width, math.ceil(x)+4)
        rect = (a, 5+30*mode, b-a, 24)
        if a < b and rect not in regions:
            regions.append(rect)
    return tuple(regions)
