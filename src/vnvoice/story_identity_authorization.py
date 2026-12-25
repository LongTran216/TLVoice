"""Source-scoped identity candidates, not facts or global aliases.
A repeated form of address plus a unique full-name suffix can open an
otherwise blocked *review* path. Local ownership and identity witnesses
remain separate; the two model passes must each justify the link.
"""
import re
from bisect import bisect_left, bisect_right
from collections import defaultdict
from .story_dynamic_identity import _DESC
from .story_identity_graph import family
from .story_structure import row_narrative_evidence, content_type
from .story_unified import check_cancel, UNKNOWN

_DESC_RE=re.compile(r'(?<!\w)('+_DESC+r')(?!\w)',re.I)
_ADDRESS=re.compile(r'^\s*["“‘«「『\']?\s*(?:muội muội|sư muội|sư tỷ|tỷ tỷ|ca ca|sư huynh|huynh đệ|tiểu thư|công tử)\s+',re.I)

class IdentityAuthorization:
    def __init__(self, graph, cancel=None):
        self.graph=graph;self.rows=graph.rows;self.descriptions={};self.addresses=defaultdict(list);self.address_offsets={}
        if not graph.short_pattern:return
        for j,r in enumerate(self.rows):
            check_cancel(cancel,j)
            if r.kind=='narration':
                body=row_narrative_evidence(r)
                self.descriptions[j]=[(family(m[0].casefold()),m[0],m.start(),m.end()) for m in _DESC_RE.finditer(body)]
        for j,r in enumerate(self.rows):
            check_cancel(cancel,j)
            if r.kind!='dialogue' or content_type(r)!='dialogue':continue
            head=_ADDRESS.match(r.text)
            if not head:continue
            m=graph.short_pattern.match(r.text,head.end())
            if not m or not all(w[0].isupper() for w in m[0].split()) or not re.match(r'\s*[,，.!?。！？…:："”]|\s*$',r.text[m.end():]):continue
            # Do not presume the person addressed is the speaker. Store the
            # actual address and nearby narrator descriptors as separate facts.
            for k in range(max(0,j-3),min(len(self.rows),j+4)):
                for f,desc,x,y in self.descriptions.get(k,()):
                    if not self.safe(r.start,self.rows[k].start+x,f):continue
                    self.addresses[f].append((j,k,graph.short[m[0].casefold()],r.text[head.start():m.end()],desc))
        for f,entries in self.addresses.items():
            self.address_offsets[f]=[self.rows[v[0]].start for v in entries]
    def safe(self,a,b,f):
        lo,hi=sorted((a,b))
        p=bisect_left(self.graph.barriers,lo)
        if p<len(self.graph.barriers) and self.graph.barriers[p]<=hi:return False
        return not any(lo<=x<=hi and g==f for x,g in self.graph.competing)
    def candidates(self,targets,a,b,*,limit=2):
        from .story_dynamic_identity import is_provisional
        groups={}
        for i in targets:
            r=self.rows[i]; possible=defaultdict(list)
            if (r.speaker!=UNKNOWN and not is_provisional(r.speaker)) or r.review=='confirmed':continue
            for k in range(max(a,i-3),min(b,i+4)):
                for f,desc,x,y in self.descriptions.get(k,()):
                    if not self.safe(r.start,self.rows[k].start+x,f):continue
                    options=defaultdict(dict)
                    offsets=self.address_offsets.get(f,())
                    lo=bisect_left(offsets,r.start-18000);hi=bisect_right(offsets,r.start+18000)
                    for j,n,name,quote,near in self.addresses.get(f,())[lo:hi]:
                        if j==i or abs(self.rows[j].start-r.start)>18000 or not self.safe(r.start,self.rows[j].start,f) or not self.safe(r.start,self.rows[n].start,f):continue
                        options[name].setdefault(j,(j,n,quote,near))
                    if len(options)!=1:continue
                    name,anchors=next(iter(options.items()))
                    if len(anchors)<2:continue
                    chosen=sorted(anchors.values(),key=lambda v:(abs(self.rows[v[0]].start-r.start),v[0]))[:2]
                    possible[(f,name)].append((k,desc,chosen))
            if len(possible)!=1:continue
            (f,name),local=next(iter(possible.items()))
            # A target has one candidate path. Two repeated address witnesses
            # and a full-name source are necessary but not semantic proof.
            chosen=local[0][2]; key=(f,name,tuple(sorted(v[0] for v in chosen)))
            if key not in groups:
                if len(groups)>=limit:continue
                j,x,y,quote=self.graph.name_sources[name]
                witnesses=[dict(id=v[0],quote=v[2],kind='address') for v in chosen]
                witnesses.append(dict(id=j,quote=quote,kind='full_name'))
                nearby=[]
                # Include the containing source sentence for the full name,
                # rather than asking the model to reason from a bare spelling.
                nr=self.rows[j];body=nr.text;pos=x-nr.start;end=y-nr.start
                left=max([m.end() for m in re.finditer(r'[.!?。！？\r\n]',body[:pos])]+[0]);right_match=re.search(r'[.!?。！？\r\n]',body[end:]);right=end+right_match.end() if right_match else len(body)
                left=max(left,pos-80);right=min(right,end+120)
                nearby.append(dict(id=j,start=nr.start+left,end=nr.start+right,text=body[left:right],kind='full_name_context'))
                for address,n,_,near in chosen:
                    body=self.rows[n].text; pos=body.casefold().find(near.casefold())
                    if pos<0:continue
                    # Supply source context beside each address, not a synthetic relation.
                    left=max(0,pos-65);right=min(len(body),pos+len(near)+100)
                    nearby.append(dict(id=n,start=self.rows[n].start+left,end=self.rows[n].start+right,text=body[left:right],address_id=address))
                    ar=self.rows[address];part=ar.text[:180]
                    nearby.append(dict(id=address,start=ar.start,end=ar.start+len(part),text=part,kind='address_context'))
                groups[key]=dict(candidate=name,descriptor_family=f,targets=[],witnesses=witnesses,nearby_context=nearby,status='unverified-identity-link')
            groups[key]['targets'].append(dict(id=i,local=[dict(id=k,descriptor=d) for k,d,_ in local]))
        return list(groups.values())


def authorize(item,prompt,rows,allowed,narrative,canonical,citations,anon=None):
    """Validate an explicit two-part claim using independently built candidates.
    Never allow remote excerpts to replace local attribution citations.
    """
    i=item['id']; evidence=item.get('identity_evidence')
    # A vocative addressed to this candidate is not its own self-introduction.
    head=_ADDRESS.match(rows[i].text)
    if head and any(rows[i].text[head.end():].casefold().startswith(n.casefold()) for n in (canonical,' '.join(canonical.split()[-2:]))):return False
    if not isinstance(evidence,list) or not 3<=len(evidence)<=6:return False
    for bridge in prompt.get('identity_authorizations',[]):
        if bridge['candidate']!=canonical:continue
        target=next((t for t in bridge['targets'] if t['id']==i),None)
        if not target:continue
        # Do not let a name candidate stand in for ownership. Until a semantic
        # evaluator is calibrated, require the independent direct anonymous
        # speech anchor on this very target, from the same descriptor family.
        if not anon or family(anon.label.split(' [chưa rõ tên @',1)[0].casefold())!=bridge['descriptor_family']:continue
        if not any(j==anon.evidence_row and anon.quote in q for j,q in citations):continue
        required={(w['id'],w['quote']) for w in bridge['witnesses']}
        provided=set()
        for w in evidence:
            if not isinstance(w,dict) or type(w.get('id')) is not int or not isinstance(w.get('quote'),str):break
            j,q=w['id'],w['quote']
            if not 0<=j<len(rows) or (j,q) not in required or q not in rows[j].text:break
            provided.add((j,q))
        else:
            if provided!=required:continue
            for local in target['local']:
                j,d=local['id'],local['descriptor']
                if j not in narrative:continue
                for k,q in citations:
                    if k!=j:continue
                    # Exact local citation must cover a narrator descriptor,
                    # not just a homonym inside embedded dialogue.
                    for m in re.finditer(re.escape(q),allowed[j]['text']):
                        if re.search(r'(?<!\w)'+re.escape(d)+r'(?!\w)',narrative[j][m.start():m.end()],re.I):return True
    return False
