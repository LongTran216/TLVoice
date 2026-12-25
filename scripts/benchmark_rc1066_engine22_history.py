"""Replay known reference answers to test acceptance, never model accuracy."""
import argparse,hashlib,json,re,sys,tempfile,time,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))

def main():
    from vnvoice.character_director import parse_story
    from vnvoice.story_narrative_v2 import review
    from vnvoice.story_structure import row_narrative_evidence
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,default=ROOT/'reports'/'rc1066_engine22_history.json');a=p.parse_args()
    if a.source.suffix.lower()=='.zip':
        with zipfile.ZipFile(a.source) as z:s=z.read('source.txt').decode('utf-8-sig')
    else:s=a.source.read_text(encoding='utf-8-sig')
    s=s.replace('\r\n','\n').replace('\r','\n');digest=hashlib.sha256(s.encode()).hexdigest()
    if digest!='735300d79888dd048163fe52a6f9a0de88afcc54ad8525e0c944b56bb556477e':p.error('Cần đúng Test(2).zip gốc')
    rows=parse_story(s);u='Chưa xác định';ref=json.loads((ROOT/'reports'/'rc1066_h_assistant_reference.json').read_text(encoding='utf-8'));lookup={(r.start,r.end,r.text):i for i,r in enumerate(rows)};labels={lookup[(x['start'],x['end'],x['text'])]:x['speaker'] for x in ref};wanted={i:n for i,n in labels.items() if rows[i].speaker==u}
    def run(history):
        groups=0;seen=set();details=[];max_extra=0;history_groups=0;history_items=0
        def provider(e,m,p,verify=False):
            nonlocal groups,max_extra,history_groups,history_items
            if not verify:
                groups+=1
                if p.get('prior_hypotheses'):history_groups+=1;history_items+=len(p['prior_hypotheses'])
            else:assert not p.get('prior_hypotheses')
            for h in p.get('prior_hypotheses',[]):
                assert h['end']<=rows[p['targets'][0]].start and h['status']=='unconfirmed_agreement'
                for c in h['citations']:assert s[c['start']:c['end']]==c['quote'] and c['end']<=rows[p['targets'][0]].start
            for v in p.get('identity_source_excerpts',[]):assert s[v['start']:v['end']]==v['text']
            for v in p.get('historical_evidence',[]):assert s[v['start']:v['end']]==v['quote'] and v['end']<=rows[p['context'][0]['id']].start
            for b in p.get('identity_authorizations',[]):
                for v in b['nearby_context']:assert s[v['start']:v['end']]==v['text']
            max_extra=max(max_extra,len(json.dumps({k:v for k,v in p.items() if k not in ('engine','context','targets')},ensure_ascii=False)))
            result=[]
            for i in p['targets']:
                if i not in wanted:continue
                name=wanted[i];seen.add(i);candidates=[]
                for c in p['context']:
                    j=c['id'];text=c['text']
                    if c['kind']!='narration' or not text.strip():continue
                    body=row_narrative_evidence(rows[j]);m=re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',body,re.I)
                    q=text[max(0,m.start()-100):min(len(text),m.end()+120)].strip() if m else text.strip()[:180]
                    if len(q)>=3:candidates.append((0 if m else 1,abs(j-i),j,q))
                candidates.sort();item=dict(id=i,speaker=name,evidence=[dict(id=j,quote=q) for _,_,j,q in candidates[:2]])
                bridge=next((b for b in p.get('identity_authorizations',[]) if b['candidate']==name and any(t['id']==i for t in b['targets'])),None)
                anchor=next((x for x in p.get('anonymous_candidates',[]) if x['target']==i),None)
                if bridge and anchor:
                    item['evidence']=[dict(id=anchor['evidence_row'],quote=anchor['quote'])];item['identity_evidence']=[dict(id=w['id'],quote=w['quote']) for w in bridge['witnesses']]
                result.append(item)
            return {'results':result}
        t=time.perf_counter()
        with tempfile.TemporaryDirectory() as td:
            out,stats=review(s,rows,endpoint='x',model='x',probe=False,request=provider,budget=2000,source_memory=True,semantic_history=history,evidence_path=Path(td)/'evidence.db')
        elapsed=time.perf_counter()-t
        assert ''.join(r.text for r in out)==s and stats['completed_targets']==stats['planned_targets']
        for i in wanted:
            if out[i].speaker==wanted[i]:details.append(dict(start=rows[i].start,end=rows[i].end,speaker=out[i].speaker,text=rows[i].text))
        return dict(seconds=round(elapsed,3),matches=sum(out[i].speaker==n for i,n in wanted.items()),unknown=sum(out[i].speaker==u for i in wanted),wrong=sum(out[i].speaker not in (u,n) for i,n in wanted.items()),groups=groups,completed_targets=stats['completed_targets'],calls=stats['calls'],identity_link_agreements=stats['identity_link_agreements'],identity_source_groups=stats['identity_source_groups'],identity_authorization_groups=stats['identity_authorization_groups'],disk_memory_groups=stats['disk_memory_groups'],disk_evidence_rows=stats['disk_evidence_rows'],max_extra_json_chars=max_extra,history_groups=history_groups,history_items=history_items,history_saved=stats['semantic_hypotheses_saved'],disputed_prior_roles=stats['disputed_prior_roles'],validation_reasons=stats['validation_reasons'],matched_details=details)
    # Ablation: same 2.1 verifier in both runs; provider is denied retrieved context in baseline.
    old=run(False);new=run(True)
    result=dict(note='Ablation on the same 2.2 verifier; both use source memory; baseline disables speculative reader history. Reference answers are supplied, not inferred. No Qwen inference, no accuracy measurement.',source_sha256=digest,source_characters=len(s),segments=len(rows),offline_unknown=sum(r.speaker==u for r in rows),reference_unknown=len(wanted),source_preserved=True,without_history=old,with_history=new)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v if k not in ('without_history','with_history') else {x:y for x,y in v.items() if x!='matched_details'} for k,v in result.items()},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
