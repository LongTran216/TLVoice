"""Bounded per-snapshot visual detail store; newest ranges overlay older ones."""
from collections import OrderedDict

class DetailStore:
    def __init__(self, limit=64):
        self.limit=limit
        self.entries=OrderedDict()
    def clear(self):
        self.entries.clear()
    def put(self,key,data):
        mode,path,a,b=key
        if mode not in (0,1) or not 0<=a<b: return
        self.entries[key]=data
        self.entries.move_to_end(key)
        while len(self.entries)>self.limit: self.entries.popitem(last=False)
    def ranges(self,mode,path,start,end):
        return [(a,b,data) for (m,p,a,b),data in self.entries.items() if m==mode and p==path and a<end and b>start]
    def keys(self):
        return tuple(self.entries)
