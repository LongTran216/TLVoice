"""Conservative stroke-level repair for OCR-confirmed text regions."""
from __future__ import annotations
from .exact_visual_cache import ExactVisualCache


def _patch_geometry(frame, boxes, padding):
    """Exact source context used by the stroke repair."""
    h,w = frame.shape[:2]
    # Allocate only the union of text boxes plus context and dilation margin.
    boxes=[(int(x),int(y),int(bw),int(bh)) for x,y,bw,bh in boxes
           if bw>0 and bh>0 and x+bw+2>0 and y+bh+2>0 and x-2<w and y-2<h]
    if not boxes: return None
    margin=max(8,padding+4)+4
    left=max(0,min(x for x,y,bw,bh in boxes)-margin)
    top=max(0,min(y for x,y,bw,bh in boxes)-margin)
    right=min(w,max(x+bw for x,y,bw,bh in boxes)+margin)
    bottom=min(h,max(y+bh for x,y,bw,bh in boxes)+margin)
    return boxes, (left,top,right,bottom)


def _repair_patch(frame, boxes, padding=5):
    """Return only the candidate crop; never mutate the source."""
    import cv2
    import numpy as np
    geometry=_patch_geometry(frame,boxes,padding)
    if geometry is None: return None
    boxes,(left,top,right,bottom)=geometry
    h,w=frame.shape[:2]
    local=frame[top:bottom,left:right]
    mask=np.zeros(local.shape[:2],np.uint8)
    for x,y,bw,bh in boxes:
        x0,y0=max(0,x-2),max(0,y-2)
        x1,y1=min(w,x+bw+2),min(h,y+bh+2)
        if x1<=x0 or y1<=y0: continue
        gray=cv2.cvtColor(frame[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
        k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))
        bright=cv2.morphologyEx(gray,cv2.MORPH_TOPHAT,k)
        dark=cv2.morphologyEx(gray,cv2.MORPH_BLACKHAT,k)
        strokes=((bright>=28)|(dark>=32)).astype(np.uint8)*255
        # Avoid treating an entire textured rectangle as text.
        if not np.any(strokes) or np.count_nonzero(strokes)>strokes.size*.65: strokes[:]=255
        mask[y0-top:y1-top,x0-left:x1-left] |= strokes
    if not np.any(mask): return None
    mask=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    x,y,bw,bh=cv2.boundingRect(mask)
    margin=max(8,padding+4)
    x0,y0=max(0,x-margin),max(0,y-margin)
    x1,y1=min(local.shape[1],x+bw+margin),min(local.shape[0],y+bh+margin)
    patch=cv2.inpaint(local[y0:y1,x0:x1],mask[y0:y1,x0:x1],3,cv2.INPAINT_TELEA)
    return (slice(top+y0,top+y1),slice(left+x0,left+x1)),patch


def repair(frame, boxes, padding=5):
    result=frame.copy()
    candidate=_repair_patch(frame,boxes,padding)
    if candidate is not None:
        region,patch=candidate
        result[region]=patch
    return result


def visual_boxes(frame, roi):
    """Conservative bright outlined glyph candidates inside user-selected ROI."""
    import cv2
    import numpy as np
    h,w=frame.shape[:2]; x,y,bw,bh=map(int,roi)
    x0,y0=max(0,x),max(0,y); x1,y1=min(w,x+bw),min(h,y+bh)
    if x1<=x0 or y1<=y0: raise ValueError('Vùng phụ đề không hợp lệ')
    g=cv2.cvtColor(frame[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY)
    k=cv2.getStructuringElement(cv2.MORPH_RECT,(7,7))
    top=cv2.morphologyEx(g,cv2.MORPH_TOPHAT,k)
    dark=cv2.erode(g,k)
    m=((g>=155)&(top>=18)&(dark.astype('int16')+55<g)).astype('uint8')*255
    m=cv2.dilate(m,np.ones((3,5),np.uint8))
    n,_,stats,_=cv2.connectedComponentsWithStats(m)
    candidates=[]
    for a,b,c,d,area in stats[1:]:
        if 5<=d<=min(100,g.shape[0]) and c>=3 and area>=12 and c<=g.shape[1]*.9:
            candidates.append((x0+int(a),y0+int(b),int(c),int(d)))
    # Require multiple aligned glyph groups to reduce isolated background highlights.
    return [a for a in candidates if any(a!=b and abs((a[1]+a[3]/2)-(b[1]+b[3]/2))<=max(a[3],b[3])*.65 and abs(a[0]-b[0])<max(a[3],b[3])*12 for b in candidates)]


class VisualBoxCache:
    """Exact recent ROI snapshots per export; never cache repaired pixels."""
    def __init__(self, max_bytes=8*1024*1024):
        self.max_bytes=max_bytes
        self._cache=ExactVisualCache(max_bytes)

    def get(self, frame, roi):
        h,w=frame.shape[:2]; x,y,bw,bh=map(int,roi)
        crop=frame[max(0,y):min(h,y+bh),max(0,x):min(w,x+bw)]
        key=(tuple(roi),frame.shape,frame.dtype.str)
        cached=self._cache.get(key,crop)
        if cached is not None:
            return list(cached)
        boxes=visual_boxes(frame,roi)
        self._cache.put(key,crop,tuple(boxes))
        return boxes


class ProPatchCache:
    """Exact recent source-context/patch pairs, bounded per export.

    Only successful stroke candidates are cached. Full-frame fallback is
    deliberately never cached, since it has different context requirements.
    """
    def __init__(self,max_bytes=8*1024*1024):
        self.max_bytes=max(0,int(max_bytes))
        self._cache=ExactVisualCache(self.max_bytes)
        self.hits=0

    @property
    def entry(self):
        latest=self._cache.latest
        if latest:
            key,original,(region,patch),_=latest
            return key,original,region,patch
        return None

    def get(self,frame,boxes,padding):
        import numpy as np
        geometry=_patch_geometry(frame,boxes,padding)
        if geometry is None:
            return None
        valid,(left,top,right,bottom)=geometry
        crop=frame[top:bottom,left:right]
        key=(frame.shape,frame.dtype.str,tuple(valid),padding,left,top,right,bottom)
        cached=self._cache.get(key,crop)
        if cached is not None:
            region,patch=cached
            self.hits+=1
            return region,patch.copy()
        candidate=_repair_patch(frame,valid,padding)
        if candidate is not None:
            region,patch=candidate
            if crop.nbytes+patch.nbytes<=self.max_bytes and np.any(patch!=frame[region]):
                self._cache.put(key,crop,(region,patch.copy()),extra_bytes=patch.nbytes)
        return candidate


def repair_checked(frame, boxes, roi, padding=5, *, inplace=False, visual_cache=None, patch_cache=None, motion=None):
    """Compare only the repaired crop. Export owns its frame; preview keeps a copy.

    Preserve the legacy full-frame fallback and its exact acceptance decision.
    """
    import numpy as np
    from .smart_subtitle_removal import make_mask
    import cv2
    boxes=list(boxes)
    ocr_confirmed=bool(boxes)
    boxes=boxes+(visual_cache.get(frame,roi) if visual_cache is not None else visual_boxes(frame,roi))
    if not boxes:
        if motion is not None: motion.reset()
        return (frame if inplace else frame.copy()),False
    candidate=patch_cache.get(frame,boxes,padding) if patch_cache is not None else _repair_patch(frame,boxes,padding)
    if motion is not None:
        if ocr_confirmed and candidate is not None:
            candidate=motion.improve(frame,boxes,roi,padding,candidate)
        else:
            motion.reset()
    if candidate is not None:
        region,patch=candidate
        if np.any(patch!=frame[region]):
            result=frame if inplace else frame.copy()
            result[region]=patch
            return result,True
    if motion is not None: motion.reset()
    # Retain the exact legacy fallback for unchanged stroke repair.
    mask=make_mask(frame.shape,boxes,padding=padding)
    result=cv2.inpaint(frame,mask,3,cv2.INPAINT_TELEA)
    return result,bool(np.any(result!=frame))

def preview_pro(source, *, second=0, region=None):
    import cv2
    from .balanced_subtitle_removal import preview_balanced_frame
    before,after,count=preview_balanced_frame(source,second=second,region=region,pro=True)
    if not count: raise RuntimeError('Không phát hiện vùng chữ hoặc ảnh không thay đổi. Hãy chọn ROI sát phụ đề và thử thời điểm khác.')
    return tuple(cv2.imencode('.png',f)[1].tobytes() for f in (before,after))
