"""Conservative two-frame background evidence for Pro subtitle repair.

Integer translation only. Never propagate synthesized pixels, never replace
pixels outside the spatial repair, and reject ambiguous or inconsistent motion.
The prior states are bounded copies of *unmodified* sources and exclusion masks.
Older donors require a verified adjacent chain and direct photometric support.
"""
from __future__ import annotations


class MotionBackground:
    def __init__(self, max_bytes=8*1024*1024, max_shift=24, history_depth=2):
        self.max_bytes=max(0,int(max_bytes))
        self.max_shift=max(0,min(24,int(max_shift)))
        self.history_depth=max(1,min(2,int(history_depth)))
        self.previous=None
        self.older=None
        self.older_shift=None
        self.older_frames=0
        self.older_pixels=0
        self.attempts=0
        self.accepted=0
        self.pixels=0

    @property
    def retained_bytes(self):
        return sum(item[1].nbytes+item[2].nbytes for item in (self.previous,self.older) if item is not None)

    def reset(self):
        self.previous=None
        self.older=None
        self.older_shift=None

    def improve(self, frame, boxes, roi, padding, candidate):
        """Return spatial candidate with locally verified clean donor pixels.

        Call once per sequential frame before any in-place write. Call reset on
        missing OCR evidence/fallback. Exact spatial cache stays independent.
        """
        import cv2
        import numpy as np
        prior=self.previous
        older,older_shift=self.older,self.older_shift
        self.reset()
        if candidate is None or not boxes or not self.max_shift:
            return candidate
        h,w=frame.shape[:2]
        x,y,bw,bh=map(int,roi)
        margin=self.max_shift+12
        x0,y0=max(0,x-margin),max(0,y-margin)
        x1,y1=min(w,x+bw+margin),min(h,y+bh+margin)
        region,patch=candidate
        ry,rx=region
        if (x1<=x0 or y1<=y0 or frame.ndim!=3 or frame.shape[2]!=3
                or frame.dtype!=np.uint8 or ry.start<y0 or ry.stop>y1
                or rx.start<x0 or rx.stop>x1 or (x1-x0)*(y1-y0)*4>self.max_bytes):
            return candidate
        crop=frame[y0:y1,x0:x1]
        blocked=np.zeros(crop.shape[:2],np.uint8)
        # Exclude full prior boxes, not merely the detected glyph strokes.
        pad=max(0,int(padding))+4
        for bx,by,bww,bhh in boxes:
            bx,by,bww,bhh=map(int,(bx,by,bww,bhh))
            if bww<=0 or bhh<=0: continue
            l,t=max(x0,bx-pad),max(y0,by-pad)
            r,b=min(x1,bx+bww+pad),min(y1,by+bhh+pad)
            if r>l and b>t: blocked[t-y0:b-y0,l-x0:r-x0]=1
        if not blocked.any(): return candidate
        key=(frame.shape,x0,y0,x1,y1,pad,tuple(roi))
        if prior is not None and prior[0]==key and np.array_equal(prior[1],crop):
            self.previous=(key,prior[1],blocked | prior[2])
            return candidate
        self.previous=(key,crop.copy(),blocked)
        if prior is None or prior[0]!=key: return candidate
        _,prev,old_blocked=prior
        changed=np.any(patch!=frame[region],axis=2)
        if not changed.any(): return candidate
        self.attempts+=1
        shift=self._translation(prev,crop,old_blocked,blocked)
        if shift is None: return candidate
        # A verified adjacent link is required even when the previous frame
        # has no exposed donor pixels: it can still bridge to the older frame.
        adjacent=self._verified_overlap(prev,crop,old_blocked,blocked,shift)
        if adjacent is None: return candidate
        if self.history_depth==2 and self.retained_bytes+prev.nbytes+old_blocked.nbytes<=self.max_bytes:
            self.older=prior
            self.older_shift=shift
        geometry=(rx.start-x0,ry.start-y0,rx.stop-x0,ry.stop-y0)
        output,actual=self._donate(patch,changed,prev,old_blocked,shift,adjacent,geometry)
        extra=0
        if (self.history_depth==2 and older is not None and older[0]==key
                and older_shift is not None and changed.any()):
            # Older evidence only fills an occlusion (or out-of-bounds
            # donor). Never bypass a local veto on a visible nearer donor.
            bounds=self._donor_geometry(old_blocked,shift,geometry)
            if bounds is not None:
                *_,dest,source=bounds
                changed[dest] &= old_blocked[source]!=0
            total=(shift[0]+older_shift[0],shift[1]+older_shift[1])
            _,old,mask=older
            # Do not run another template search. A composed translation must
            # independently pass the same full visible-area and local gates.
            if self._has_visible_donor(changed,mask,total,geometry):
                direct=self._verified_overlap(old,crop,mask,blocked,total)
                if direct is not None:
                    output,extra=self._donate(output,changed,old,mask,total,direct,geometry)
        if extra:
            self.older_frames+=1
            self.older_pixels+=extra
        if actual+extra:
            self.accepted+=1
            self.pixels+=actual+extra
        return region,output

    @staticmethod
    def _verified_overlap(prev,crop,old_blocked,blocked,shift):
        import cv2
        dx,dy=shift
        ch,cw=blocked.shape
        l,t=max(0,-dx),max(0,-dy)
        r,b=min(cw,cw-dx),min(ch,ch-dy)
        if r<=l or b<=t: return None
        common=(blocked[t:b,l:r]==0)&(old_blocked[t+dy:b+dy,l+dx:r+dx]==0)
        delta=cv2.absdiff(crop[t:b,l:r],prev[t+dy:b+dy,l+dx:r+dx]).max(axis=2)
        count=int(common.sum())
        bad=common&(delta>6)
        if count<512 or int(bad.sum())*100>count or float(delta[common].mean())>2:
            return None
        return l,t,r,b,common,bad

    @staticmethod
    def _donor_geometry(mask,shift,geometry):
        dx,dy=shift
        ch,cw=mask.shape
        pl,pt,pr,pb=geometry
        il,it,ir,ib=max(0,-dx,pl),max(0,-dy,pt),min(cw,cw-dx,pr),min(ch,ch-dy,pb)
        if ir<=il or ib<=it: return None
        dest=(slice(it-pt,ib-pt),slice(il-pl,ir-pl))
        source=(slice(it+dy,ib+dy),slice(il+dx,ir+dx))
        return il,it,ir,ib,dest,source

    @classmethod
    def _has_visible_donor(cls,changed,mask,shift,geometry):
        bounds=cls._donor_geometry(mask,shift,geometry)
        if bounds is None: return False
        *_,dest,source=bounds
        return bool((changed[dest] & (mask[source]==0)).any())

    def _donate(self,patch,changed,prev,old_blocked,shift,verified,geometry):
        import numpy as np
        bounds=self._donor_geometry(old_blocked,shift,geometry)
        if bounds is None: return patch,0
        il,it,ir,ib,dest,source=bounds
        eligible=changed[dest]&(old_blocked[source]==0)
        if not eligible.any(): return patch,0
        l,t,r,b,common,bad=verified
        local=(slice(it-t,ib-t),slice(il-l,ir-l))
        support=self._local_counts(common,local)
        conflicts=self._local_counts(bad,local)
        allowed=eligible&(support>=32)&(conflicts==0)
        if not allowed.any(): return patch,0
        # Newest verified donor wins, even if equal to the spatial candidate.
        # Never overwrite these pixels with older evidence.
        changed[dest][allowed]=False
        donor=prev[source]
        actual=int(np.count_nonzero(allowed & np.any(donor!=patch[dest],axis=2)))
        if not actual: return patch,0
        output=patch.copy()
        output[dest][allowed]=donor[allowed]
        return output,actual

    @staticmethod
    def _local_counts(mask, region):
        """Exactly the full 25x25 zero-padded box sum, cropped to region."""
        import cv2
        y,x=region
        h,w=mask.shape
        y0,x0=max(0,y.start-12),max(0,x.start-12)
        y1,x1=min(h,y.stop+12),min(w,x.stop+12)
        sums=cv2.boxFilter(mask[y0:y1,x0:x1].astype('float32'),-1,(25,25),
                           normalize=False,borderType=cv2.BORDER_CONSTANT)
        return sums[y.start-y0:y.stop-y0,x.start-x0:x.stop-x0]

    def _translation(self, prev, current, old_blocked, blocked):
        import cv2
        import numpy as np
        h,w=blocked.shape; radius=self.max_shift; side=20
        if min(h,w)<side+2*radius: return None
        # Fixed small set of distributed anchors; require two unique matches
        # and reject any other trustworthy anchor with conflicting motion.
        ys=np.linspace(radius,h-radius-side,4,dtype=int)
        xs=np.linspace(radius,w-radius-side,5,dtype=int)
        matches=[]
        for y in sorted(set(ys)):
            for x in sorted(set(xs)):
                if blocked[y:y+side,x:x+side].any(): continue
                template=current[y:y+side,x:x+side]
                gray=cv2.cvtColor(template,cv2.COLOR_BGR2GRAY)
                if float(gray.std())<8: continue
                search=prev[y-radius:y+side+radius,x-radius:x+side+radius]
                score=cv2.matchTemplate(search,template,cv2.TM_SQDIFF_NORMED)
                best,_,(mx,my),_=cv2.minMaxLoc(score)
                if not np.isfinite(best) or best>.003: continue
                score[max(0,my-1):my+2,max(0,mx-1):mx+2]=1
                if float(score.min())<best+.001: continue
                dx,dy=mx-radius,my-radius
                if old_blocked[y+dy:y+dy+side,x+dx:x+dx+side].any(): continue
                # A trustworthy stationary or conflicting anchor makes the
                # final consensus impossible, irrespective of later anchors.
                if (dx==0 and dy==0) or (matches and (dx,dy)!=matches[0][:2]):
                    return None
                matches.append((dx,dy,x,y))
        if len(matches)<2: return None
        dx,dy,ax,ay=matches[0]
        if (dx==0 and dy==0) or any((a,b)!=(dx,dy) for a,b,_,_ in matches): return None
        if not any(abs(x-ax)>=side or abs(y-ay)>=side for _,_,x,y in matches[1:]): return None
        return dx,dy
