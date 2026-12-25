"""Pure timeline editing rules, milliseconds throughout."""
def edit_interval(start, end, delta, mode, duration, snap=0):
    if delta == 0: return start, end
    duration = max(duration, end)
    if snap:
        anchor = end if mode == 'right' else start
        delta = round((anchor + delta)/snap)*snap-anchor
    if mode == 'left': return max(0,min(end-1,start+delta)),end
    if mode == 'right': return start,max(start+1,min(duration,end+delta))
    shift=max(-start,min(duration-end,delta))
    return start+shift,end+shift


def thumbnail_tiles(start, width, left, right, tile_width):
    """Visible tile positions, bounded by viewport rather than zoom."""
    import math
    if width <= 0 or tile_width <= 0 or right <= left or left >= start + width or right <= start: return []
    first=max(0,math.floor((left-start)/tile_width))
    last=min(math.ceil(width/tile_width),math.ceil((right-start)/tile_width))
    return [(start+i*tile_width,min(tile_width,width-i*tile_width)) for i in range(first,last)]

def drag_mode(x,left,right,force_move=False):
    if force_move or right-left<24: return 'move'
    edge=min(7,(right-left)/3)
    return 'left' if x-left<edge else 'right' if right-x<edge else 'move'


def visible_peak_indices(count, start, end, left, right):
    """Bound waveform iteration to the viewport, including edge pixels."""
    import math
    if count <= 0 or end <= start or right < left:
        return range(0)
    step = (end-start)/count
    first = max(0, math.floor((left-start)/step)-1)
    last = min(count, math.ceil((right-start)/step)+2)
    return range(first, max(first,last))


def group_drag_delta(intervals, anchor, delta, duration, snap=0):
    """Clamp a shared translation, preserving relative positions and durations."""
    intervals = tuple(intervals)
    if not intervals or any(a < 0 or b <= a for a,b in intervals):
        raise ValueError('Invalid group intervals')
    if delta == 0:
        return 0
    if snap:
        delta = round((anchor + delta) / snap) * snap - anchor
    low = -min(a for a,b in intervals)
    high = duration - max(b for a,b in intervals) if duration > 0 else delta
    if duration > 0 and high < low:
        raise ValueError('Group exceeds timeline duration')
    return max(low, min(high, delta))


def waveform_layers(overview, detail, detail_range, duration, zoom, left, right):
    """Keep overview outside the last detailed range while a new seek is pending."""
    valid = zoom > 1 and detail and detail_range and detail_range[1]>detail_range[0]
    for values, start, end in [(overview,0,duration)] + ([(detail,*detail_range)] if valid else []):
        if end<=start or not values: continue
        for i in visible_peak_indices(len(values),start,end,left,right):
            t=start+i*(end-start)/len(values)
            if valid and values is overview and detail_range[0]<=t<detail_range[1]: continue
            yield t,values[i]


class CueViewportIndex:
    """Immutable interval index; preserve table/paint order, including overlaps."""
    def __init__(self, cues):
        self.cues = tuple(cues)
        self._visible_cache = None
        self.entries = sorted((a, b, i) for i, (_, a, b, _, _) in enumerate(self.cues))
        self.starts = [a for a, _, _ in self.entries]
        self.ends = []
        maximum = float('-inf')
        for _, b, _ in self.entries:
            maximum = max(maximum, b)
            self.ends.append(maximum)
        # A long cue can keep the prefix maximum high across thousands of
        # expired cues. Store block maxima in a tree to skip those blocks.
        self._block_size = 64
        blocks = (len(self.entries) + self._block_size - 1) // self._block_size
        self._leaf = 1 << max(0, (blocks - 1).bit_length())
        self._max_tree = [float('-inf')] * (2 * self._leaf)
        for j, (_, b, _) in enumerate(self.entries):
            k = self._leaf + j // self._block_size
            self._max_tree[k] = max(self._max_tree[k], b)
        for k in range(self._leaf - 1, 0, -1):
            self._max_tree[k] = max(self._max_tree[2*k], self._max_tree[2*k+1])
        self.rows = {}
        for i, cue in enumerate(self.cues):
            self.rows.setdefault(cue[0], []).append(i)
        self.first_rows = {row: indices[0] for row, indices in self.rows.items()}

    def by_row(self, row):
        i = self.first_rows.get(row)
        return self.cues[i] if i is not None else None

    def cached_visible(self, left, right, moving=()):
        """Reuse one immutable viewport result across playhead repaints."""
        key = (left, right, frozenset(moving))
        if self._visible_cache is None or self._visible_cache[0] != key:
            self._visible_cache = (key, tuple(self.visible(left, right, key[2])))
        return self._visible_cache[1]

    def visible(self, left, right, moving=()):
        from bisect import bisect_left, bisect_right
        lo = bisect_left(self.ends, left)
        hi = bisect_right(self.starts, right)
        if hi - lo <= 128:
            positions = {i for _, b, i in self.entries[lo:hi] if b >= left}
        else:
            positions = set()
            block = self._block_size
            stack = [(1, 0, self._leaf)]
            while stack:
                node, a, b = stack.pop()
                if a*block >= hi or b*block <= lo or self._max_tree[node] < left:
                    continue
                if b-a == 1:
                    positions.update(i for _, end, i in self.entries[max(lo,a*block):min(hi,b*block)] if end >= left)
                else:
                    mid = (a+b)//2
                    stack.extend(((2*node,a,mid),(2*node+1,mid,b)))
        positions.update(i for r in moving for i in self.rows.get(r, ()))
        return [self.cues[i] for i in sorted(positions)]


def pixel_waveform(layers, to_x, left, right):
    """One maximum peak per visible pixel; retain transient peaks."""
    peaks = {}
    for t, peak in layers:
        x = int(to_x(t))
        if left <= x <= right:
            peaks[x] = max(peaks.get(x, 0), peak)
    return sorted(peaks.items())


class WaveformGeometryCache:
    """One viewport per track; peak arrays are replaced, not mutated, by canvas.

    Strong references prevent identity reuse and bound retention to two arrays.
    Pixel geometry changes with source arrays, view dimensions, zoom or offset.
    """
    def __init__(self):
        self._entry = None

    def points(self, overview, detail, detail_range, duration, zoom, offset, width, left):
        key = (detail_range, duration, zoom, offset, width, left)
        entry = self._entry
        if entry is not None and entry[0] is overview and entry[1] is detail and entry[2] == key:
            return entry[3]
        scale = max(1, width-left-2)*zoom/max(1,duration)
        end = offset+(width-left+1)/scale
        points = tuple(pixel_waveform(waveform_layers(overview,detail,detail_range,duration,zoom,offset,end),
                                      lambda t: left+(t-offset)*scale,left,width))
        self._entry = (overview, detail, key, points)
        return points


def playhead_dirty_spans(previous_x, new_x, left, width):
    """Return clipped repaint strips for a two-pixel playhead and its old location."""
    if previous_x == new_x or width <= left:
        return ()
    strips = []
    for x in (previous_x, new_x):
        a, b = max(left, x-2), min(width, x+3)
        if a < b:
            strips.append((a, b-a))
    if len(strips) == 2:
        a, b = sorted(strips)
        if a[0]+a[1] >= b[0]:
            return ((a[0], max(a[0]+a[1],b[0]+b[1])-a[0]),)
    return tuple(strips)


def follow_offset(position, offset, duration, zoom):
    """Page-follow with headroom; no viewport updates inside the current page."""
    if duration <= 0 or zoom <= 1:
        return 0
    span = duration / zoom
    maximum = max(0, int(duration - span))
    offset = max(0, min(maximum, int(offset)))
    position = max(0, min(duration, position))
    if offset <= position <= offset + span:
        return offset
    return max(0, min(maximum, round(position - span * .2)))


def ruler_ticks(duration, zoom, width, offset):
    """Choose readable 1/2/5 ticks, including subsecond zoom levels."""
    import math
    span = max(1, duration) / max(1, zoom)
    target = span / max(1, width / 90)
    base = 10 ** math.floor(math.log10(max(1, target)))
    step = int(next(n * base for n in (1, 2, 5, 10) if n * base >= target))
    step = max(1, step)
    first = max(0, math.ceil(offset / step) * step)
    last = min(duration, math.floor((offset + span) / step) * step)
    return range(first, last + 1, step), step


def ruler_label(ms, step):
    seconds, fraction = divmod(ms, 1000)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    label = f'{hours:02d}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes:02d}:{seconds:02d}'
    if step < 1000:
        label += f'.{fraction:03d}'[:(2 if step >= 100 else 3 if step >= 10 else 4)]
    return label


def waveform_pixel_slice(points, left, right):
    """Sorted immutable geometry: visit only pixels intersecting dirty area."""
    from bisect import bisect_left, bisect_right
    if right < left:
        return ()
    return points[bisect_left(points, (left, float('-inf'))):bisect_right(points, (right, float('inf')))]


def dirty_time_window(offset, scale, content_left, width, left, right):
    """Conservative time bounds for repaint, including minimum 4px cue width."""
    if scale <= 0 or right < content_left or left > width:
        return (1, 0)
    return (offset + (max(content_left, left)-content_left-5)/scale,
            offset + (min(width, right)-content_left+1)/scale)


def ruler_dirty_ticks(ticks, offset, scale, content_left, left, right, label_width):
    """Slice a global tick grid conservatively, including labels entering dirty area."""
    import math
    if not ticks or scale <= 0 or right < content_left or right < left:
        return range(0)
    # int(x) truncation and antialiasing require a small conservative margin.
    lo = offset + (left - content_left - max(0, label_width) - 5) / scale
    hi = offset + (right - content_left + 3) / scale
    start = max(0, math.ceil((lo - ticks.start) / ticks.step))
    stop = min(len(ticks), math.floor((hi - ticks.start) / ticks.step) + 1)
    return ticks[start:max(start, stop)]


def group_envelope(intervals):
    """Compute once on mouse press. Shared clamping depends only on extrema."""
    intervals=tuple(intervals)
    if not intervals or any(a<0 or b<=a for a,b in intervals):
        return ()
    return ((min(a for a,_ in intervals),max(b for _,b in intervals)),)


def cue_at_pixel(index, x, offset, scale, content_left, *, require_text=False):
    """Hit test the same minimum-width rectangles as the painter, topmost first."""
    if scale <= 0 or x < content_left:
        return None
    t = offset + (x-content_left)/scale
    for cue in reversed(index.visible(t-4/scale-1, t+1)):
        _, a, b, text, _ = cue
        if require_text and not text:
            continue
        start = content_left+(a-offset)*scale
        if start <= x <= start+max(4, (b-a)*scale):
            return cue
    return None
