"""Conservative local spatial tracklets; never infer identity or active speech."""
import math


def iou(a,b):
    x,y,w,h=a; X,Y,W,H=b
    overlap=max(0,min(x+w,X+W)-max(x,X))*max(0,min(y+h,Y+H)-max(y,Y))
    return overlap/(w*h+W*H-overlap)


class Tracklets:
    def __init__(self,max_gap_ms=750):
        self.max_gap=max_gap_ms; self.previous=[]; self.last=None; self.next_id=1; self.scene=0

    def reset(self):
        self.previous=[]; self.last=None

    def update(self,ms,boxes,*,cut=False):
        boxes=[tuple(float(v) for v in b) for b in boxes]
        if any(len(b)!=4 or not all(math.isfinite(v) for v in b) or min(b)<0 or b[2]<=0 or b[3]<=0 or b[0]+b[2]>1.000001 or b[1]+b[3]>1.000001 for b in boxes):
            raise ValueError('Invalid normalized face box')
        if cut or (self.last is not None and not 0<ms-self.last<=self.max_gap):
            self.reset(); self.scene+=1
        # Require a unique mutual match; ambiguity starts a new tracklet.
        scores=[[iou(b,p[1]) for p in self.previous] for b in boxes]
        edges=[[j for j,s in enumerate(row) if s>=.35] for row in scores]
        counts={j:sum(j in e for e in edges) for j in range(len(self.previous))}
        current=[]
        for b,e in zip(boxes,edges):
            if len(e)==1 and counts[e[0]]==1: ident=self.previous[e[0]][0]
            else: ident=self.next_id; self.next_id+=1
            current.append((ident,b))
        self.previous=current; self.last=ms
        return [{'tracklet':i,'box':list(b)} for i,b in current]
