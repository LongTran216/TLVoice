"""Scoped, directed kinship address resolution. Facts only from narration.
A title in a quote is a recipient hint, never a speaker or presence anchor.
"""
import re
from .story_roles import _head
from .story_memory import SCENE
from .story_structure import mask_narrative_text
from .story_scene_memory import _BREAK

_INVERSE = {'anh trai':('em trai','em gái','đệ đệ','muội muội','em'), 'chị gái':('em trai','em gái','đệ đệ','muội muội','em'), 'đại tỷ':('đệ đệ','muội muội','em'), 'tỷ tỷ':('đệ đệ','muội muội','em'), 'cha':('con',), 'mẹ':('con',), 'sư phụ':('đệ tử','đồ nhi'), 'nha hoàn':('tiểu thư',), 'đệ tử':('sư phụ',)}
_TITLES = {'anh trai':('anh','ca','ca ca','anh trai'), 'chị gái':('chị','tỷ','tỷ tỷ','chị gái'), 'đại tỷ':('đại tỷ','tỷ','tỷ tỷ','chị'), 'tỷ tỷ':('tỷ','tỷ tỷ','chị'), 'cha':('cha','phụ thân'), 'mẹ':('mẹ','mẫu thân'), 'sư phụ':('sư phụ',), 'nha hoàn':('nha hoàn',), 'đệ tử':('đệ tử','đồ nhi')}
_REL = re.compile(r'^là\s+('+'|'.join(sorted(_TITLES,key=len,reverse=True))+r')(?: cùng cha khác mẹ)?\s+của\s+',re.I)
_POSSESSIVE = re.compile(r'^('+'|'.join(sorted(_TITLES,key=len,reverse=True))+r')\s+của\s+',re.I)
class AddressContext:
    def __init__(self,index,ttl=8):
        self.index=index; self.ttl=ttl; self.tick=0; self.facts={}
    def narration(self,text):
        text=mask_narrative_text(text)
        reset=max((m.end() for p in (SCENE,_BREAK) for m in p.finditer(text)),default=0)
        if reset:self.facts.clear()
        for sentence in re.split(r'[.!?。！？;；\n]',text[reset:]):
            a,tail=_head(sentence.strip(),self.index)
            m=_REL.match(tail) if a else None
            if m:
                b,rest=_head(tail[m.end():],self.index)
                rel=m[1].casefold()
            else:
                # "Đại tỷ của A là B"; no inferred relation from dialogue.
                p=_POSSESSIVE.match(sentence.strip())
                if not p:continue
                b,tail=_head(sentence.strip()[p.end():],self.index)
                if not b or not tail.casefold().startswith('là '):continue
                a,rest=_head(tail[3:].strip(),self.index)
                rel=p[1].casefold()
            if not a or not b or rest or a==b:continue
            for title in _TITLES[rel]:self.facts[b,title,a]=self.tick
            for title in _INVERSE[rel]:self.facts[a,title,b]=self.tick
    def advance(self):
        self.tick+=1
        self.facts={k:v for k,v in self.facts.items() if self.tick-v<=self.ttl}
    def recipient(self,speaker,body):
        m=re.match(r'^([^,，]{1,32})[,，]',body)
        if not speaker or not m:return None
        title=m[1].strip().casefold()
        candidates={b for (a,t,b) in self.facts if a==speaker and t==title}
        return next(iter(candidates)) if len(candidates)==1 else None
