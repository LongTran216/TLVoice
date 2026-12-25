"""Count candidate work for a synthetic local timeline repaint, not GUI FPS."""
import json
from vnvoice.timeline_math import CueViewportIndex, dirty_time_window, waveform_pixel_slice


def main():
    width, content_left, duration = 1920, 184, 10_000_000
    scale = (width-content_left-2)/duration
    cues = [(i,i*1000,i*1000+700,'x','') for i in range(10_000)]
    idx = CueViewportIndex(cues)
    points = tuple((x,.5) for x in range(content_left,width))
    # An example 5-pixel repaint, expanded two pixels each side.
    left,right = 1000,1008
    lo,hi = dirty_time_window(0,scale,content_left,width,left,right)
    old = idx.cached_visible(0,(width-content_left)/scale)
    new = idx.visible(lo,hi)
    # Every cue rectangle touching the region must remain a candidate.
    assert all(c in new for c in old if content_left+c[1]*scale<=right and
               content_left+c[1]*scale+max(4,(c[2]-c[1])*scale)>=left)
    print(json.dumps({'kind':'synthetic candidate counts, not measured FPS',
                      'width_px':width,'expanded_dirty_width_px':right-left+1,
                      'cue_candidates':{'rc562':len(old),'rc563':len(new)},
                      'waveform_candidates':{'rc562':len(points),'rc563':len(waveform_pixel_slice(points,left,right))}},indent=2))


if __name__ == '__main__':
    main()
