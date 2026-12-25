"""Document identity evidence, not a global alias dictionary.

Explicit author renaming and explicit naming are graph edges. Short names
are retrieval hints only: they never establish identity, presence or speech.
All evidence retains source positions and is independent of predicted roles.
"""
from dataclasses import dataclass
from collections import defaultdict
import re
from .story_unified import check_cancel
from .story_structure import row_narrative_evidence, content_type
from .story_memory import SCENE
from .story_scene_memory import _BREAK
from .story_dynamic_identity import _DESC

# Whole author correction, no quotes or conditional prefix. The first
# descriptor must begin the sentence/paragraph, not be an object mention.
_RENAME = re.compile(r'(?im)(?:^|(?<=[.!?。！？])\s+)(?P<left>'+_DESC+r')\s*(?:\.{3}|…+)\s*không đúng\s*[,，]\s*bây giờ phải gọi là\s+(?P<right>'+_DESC+r')\s*(?=[.!?。！？\r\n]|$)')
_NAME = re.compile(r'(?im)(?:^|(?<=[.!?。！？])\s+)(?P<desc>'+_DESC+r')(?:\s+(?:này|kia))?\s+(?:tên là|có tên là)\s+')
_NEW = re.compile(r'\b(?:một|hai|ba|vài|những|các|một nhóm)\s+('+_DESC+r')\b',re.I)
# Exact action phrase in a first-person commitment and later retrospective
# narration. Matching actions are only possible identity/relationship hints.
_ACTION_WORDS=r"[^\W\d_]+(?:\s+[^\W\d_]+){1,6}?"
_COMMIT=re.compile(r'\b(?:ta|tôi|em|muội)\s+đồng ý\s+(?P<action>'+_ACTION_WORDS+r')\s+(?:cùng|với)\s+(?:ngươi|huynh|anh|em|nàng|cô)\b',re.I)
_RETRO=re.compile(r'(?im)(?:^|(?<=[.!?。！？])\s+)(?:kể từ khi|từ khi|sau khi)\s+')
_EVENT_TAIL=re.compile(r'\s+đồng ý\s+(?P<action>'+_ACTION_WORDS+r')\s+(?:cùng|với)\s+',re.I)
_EXIT = re.compile(r'(?im)(?:^\s*|(?<=[.!?。！？])\s+)('+_DESC+r')\s+(?:(?:đã|lập tức|bước nhanh|nhanh chóng|chậm rãi)\s+){0,3}(?:rời đi|rời khỏi|đi mất|biến mất)\b')

@dataclass(frozen=True)
class Edge:
    left: str
    right: str
    start: int
    end: int
    row: int
    kind: str


def family(desc):
    # A generic introduction is a competing referent for a more specific
    # clothing descriptor of the same family. Never infer the reverse link.
    for x in ('cô gái','thiếu niên','thiếu nữ','nữ tử','người phụ nữ'):
        if desc.startswith(x):return x
    return desc

class IdentityGraph:
    def __init__(self,rows,index,cancel=None,masked=None,*,retrieval=True):
        self.rows=rows; self.edges=[]; self.barriers=[]; self.competing=[]
        self.short=defaultdict(set); self.name_sources={}; self.events=defaultdict(list)
        for n in (set(index.names.values()) if retrieval else ()):
            words=n.split()
            if len(words)>=3:self.short[' '.join(words[-2:]).casefold()].add(n)
        self.short={a:next(iter(ns)) for a,ns in self.short.items() if len(ns)==1 and a not in index.names}
        short_names=set(self.short.values())
        for i,r in enumerate(rows):
            check_cancel(cancel,i)
            if r.kind!='narration':continue
            body=masked.get(i,'') if masked is not None else row_narrative_evidence(r)
            for p in (SCENE,_BREAK):self.barriers.extend(r.start+m.start() for m in p.finditer(body))
            for p in (_NEW,_EXIT):
                self.competing.extend((r.start+m.start(),family(m[1].casefold())) for m in p.finditer(body))
            for m in _RENAME.finditer(body):
                left,right=m['left'].casefold(),m['right'].casefold()
                if left!=right:self.edges.append(Edge(left,right,r.start+m.start('left'),r.start+m.end('right'),i,'rename'))
            if not index.pattern:continue
            for m in _NAME.finditer(body):
                n=index.pattern.match(body,m.end())
                if n and re.match(r'\s*(?:[,，.!?。！？;；]|$)',body[n.end():]):
                    self.edges.append(Edge(m['desc'].casefold(),index.name(n),r.start+m.start('desc'),r.start+n.end(),i,'name'))
            for m in (_RETRO.finditer(body) if retrieval else ()):
                actor=index.pattern.match(body,m.end())
                if not actor:continue
                action=_EVENT_TAIL.match(body,actor.end())
                if not action:continue
                partner=index.pattern.match(body,action.end())
                if not partner or not re.match(r'\s*(?:[,，.!?。！？]|$)',body[partner.end():]):continue
                key=' '.join(action['action'].casefold().split())
                self.events[key].append((i,r.start+m.start(),r.start+partner.end(),index.name(actor),index.name(partner)))
            if self.short:
                for m in index.pattern.finditer(body):
                    n=index.name(m)
                    if n in short_names and n not in self.name_sources:
                        self.name_sources[n]=(i,r.start+m.start(),r.start+m.end(),m[0])
        self.edges.sort(key=lambda e:e.start)
        self.barriers.sort();self.competing.sort()
        self.short={a:n for a,n in self.short.items() if n in self.name_sources}
        self.short_pattern=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(a) for a in sorted(self.short,key=lambda a:(-len(a),a)))+r')(?!\w)',re.I) if self.short else None

    def paths(self,desc,offset,*,limit=3500):
        """Return named paths through explicit local renames, no weak edges.
        Conflicting names and any local reintroduction invalidate the path.
        Each edge must fit the same bounded evidence interval.
        """
        nearby=[e for e in self.edges if abs(e.start-offset)<=limit and abs(e.end-offset)<=limit]
        def safe(path):
            lo=min([offset]+[e.start for e in path]); hi=max([offset]+[e.end for e in path])
            families={family(e.left) for e in path}|{family(e.right) for e in path if e.kind=='rename'}
            return not any(lo<=p<=hi for p in self.barriers) and not any(lo<=p<=hi and f in families for p,f in self.competing)
        results=[]; stack=[(desc,(),frozenset({desc}))]
        while stack:
            node,path,visited=stack.pop()
            if len(path)>=4:continue
            for e in nearby:
                if e.kind=='name' and e.left==node:
                    chain=path+(e,)
                    if safe(chain):results.append((e.right,chain))
                elif e.kind=='rename' and node in (e.left,e.right):
                    other=e.right if node==e.left else e.left
                    if other not in visited and safe(path+(e,)):stack.append((other,path+(e,),visited|{other}))
        return tuple(results)

    def hints(self,a,b,*,limit=3):
        """Bounded hints for the model. Not accepted as speaker evidence.
        A unique suffix in the document index is still only a hypothesis.
        """
        if not self.short_pattern:return []
        hits=[];seen=set()
        for i in range(a,b):
            r=self.rows[i]
            if r.kind not in ('dialogue','narration'):continue
            body=r.text if r.kind=='dialogue' else row_narrative_evidence(r)
            for m in self.short_pattern.finditer(body):
                key=m[0].casefold(); n=self.short[key]
                if key in seen or not all(w[0].isupper() for w in m[0].split()):continue
                # Do not count the suffix of an occurrence of its full name.
                prefix=n[:-len(key)]
                if m.start()>=len(prefix) and body[m.start()-len(prefix):m.start()].casefold()==prefix.casefold():continue
                j,start,end,quote=self.name_sources[n]
                hits.append(dict(alias=m[0],candidate=n,mention_row=i,mention_start=r.start+m.start(),name_row=j,name_start=start,name_end=end,name_quote=quote,status='unverified-short-name'))
                seen.add(key)
                if len(hits)>=limit:return hits
        return hits

    def event_hints(self,targets,*,limit=2):
        hits=[]
        for i in targets:
            r=self.rows[i]
            if r.kind!='dialogue' or content_type(r) not in ('dialogue','thought'):continue
            for m in _COMMIT.finditer(r.text):
                key=' '.join(m['action'].casefold().split())
                future=[v for v in self.events.get(key,()) if v[1]>=r.end]
                if len({(v[3],v[4]) for v in future})!=1:continue
                j,start,end,actor,partner=future[0]
                other=self.rows[j]
                hits.append(dict(target=i,commitment=m[0],event_row=j,event_start=start,event_end=end,event_quote=other.text[start-other.start:end-other.start],direction='later',candidate=actor,partner_candidate=partner,status='unverified-event-match'))
                if len(hits)>=limit:return hits
        return hits

    def source_excerpts(self,a,b,short_hints,event_hints,*,max_chars=600):
        """Return original remote narrative spans, not an inferred identity.

        Both blind passes may read the same source evidence. Candidate labels
        and weak matching relations stay exclusive to the reader pass. These
        excerpts are not licensed citations for local speech ownership.
        """
        out=[];seen=set();remaining=max_chars
        points=[(h['event_row'],h['event_start'],h['event_end']) for h in event_hints]
        points.extend((h['name_row'],h['name_start'],h['name_end']) for h in short_hints)
        for j,start,end in points:
            if a<=j<b or j in seen or not 0<=j<len(self.rows):continue
            r=self.rows[j];x=start-r.start;y=end-r.start
            if r.kind!='narration' or not 0<=x<y<=len(r.text):continue
            # Containing sentence, bounded. Never substitute or synthesize text.
            left=max([m.end() for m in re.finditer(r'[.!?。！？\r\n]',r.text[:x])]+[0])
            right_match=re.search(r'[.!?。！？\r\n]',r.text[y:]);right=y+right_match.end() if right_match else len(r.text)
            if right-left>min(400,remaining) or '\ufffc' in row_narrative_evidence(r)[left:right]:continue
            text=r.text[left:right]
            if not text.strip():continue
            out.append(dict(row=j,start=r.start+left,end=r.start+right,text=text,position='earlier' if j<a else 'later'))
            seen.add(j);remaining-=len(text)
            if remaining<30:break
        return out
