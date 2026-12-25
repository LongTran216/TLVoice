"""Bounded sequential video reader for dense motion bursts.

Use decoder-reported timestamps, never synthesize PTS from frame count.
Keep at most two frames and seek across gaps; invalid timestamps fail closed.
"""
import math


class DenseFrameReader:
    def __init__(self, cap, pos_property, step_ms, *, max_reads=64):
        self.cap=cap
        self.pos_property=pos_property
        self.step=step_ms
        self.max_reads=max_reads
        self.last_request=None
        self.previous=None
        self.current=None
        self.last_returned=None
        self.stats=dict(seeks=0,decoder_reads=0,rejected_timestamps=0,read_limit_hits=0)

    def _read(self):
        self.stats['decoder_reads']+=1
        ok,frame=self.cap.read()
        if not ok or frame is None: return None
        ms=float(self.cap.get(self.pos_property))
        if not math.isfinite(ms) or ms<0 or (self.current is not None and ms<=self.current[1]):
            self.stats['rejected_timestamps']+=1
            return None
        self.previous,self.current=self.current,(frame,ms)
        return self.current

    def __call__(self, requested):
        contiguous=self.last_request is not None and 0<requested-self.last_request<=self.step*1.5
        self.last_request=requested
        if not contiguous or self.current is None:
            self.previous=self.current=None
            self.last_returned=None
            self.stats['seeks']+=1
            if not self.cap.set(self.pos_property,requested): return None,None
            if self._read() is None: return None,None
        reads=0
        while self.current[1]<requested and reads<self.max_reads:
            # Do not decode far beyond the requested time or reuse a frame.
            reads+=1
            if self._read() is None:
                self.previous=self.current=None
                return None,None
        if self.current[1]<requested:
            self.stats['read_limit_hits']+=1
            self.previous=self.current=None
            return None,None
        candidates=[p for p in (self.previous,self.current) if p is not None and (self.last_returned is None or p[1]>self.last_returned)]
        if not candidates: return None,None
        frame,ms=min(candidates,key=lambda p:abs(p[1]-requested))
        if abs(ms-requested)>self.step/2:
            # Return the observed timestamp for explicit mismatch reporting.
            return frame,ms
        self.last_returned=ms
        return frame,ms
