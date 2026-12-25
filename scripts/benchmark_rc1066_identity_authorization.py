"""Independent baseline comparison, scripted reference labels and adversarial identity claims.
Mechanical source citations are not semantic proof; no model inference.
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''
import json,re,sys,time
from pathlib import Path
from vnvoice.character_director import parse_story
from vnvoice.story_scene_ai import scene_review,eligible
from vnvoice.story_structure import row_narrative_evidence
s=Path(sys.argv[1]).read_text(encoding='utf-8-sig');ref=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig'));u='Chưa xác định'
t=time.perf_counter();rows=parse_story(s);elapsed=time.perf_counter()-t
assert ''.join(r.text for r in rows)==s and all(s[r.start:r.end]==r.text for r in rows)
lookup={(r.start,r.end,r.text):i for i,r in enumerate(rows)}
labels={lookup[(v['start'],v['end'],v['text'])]:v['speaker'] for v in ref if (v['start'],v['end'],v['text']) in lookup}
unknown_refs={i:n for i,n in labels.items() if rows[i].speaker==u and eligible(rows[i])}
seen={False:set(),True:set()};source_groups={False:0,True:0};missing_name=set();examples=[]
bridge_ref=set();bridge_direct=set();adversarial={};negative=False
def provider(endpoint,model,p,verify=False):
    if p.get('identity_source_excerpts'):
        source_groups[verify]+=1
        for e in p['identity_source_excerpts']:assert s[e['start']:e['end']]==e['text']
        if not verify and len(examples)<3:examples.append(p['identity_source_excerpts'])
    result=[]
    for i in p['targets']:
        if i not in unknown_refs:continue
        name=unknown_refs[i];bridge=next((b for b in p.get('identity_authorizations',[]) if any(t['id']==i for t in b['targets'])),None)
        if negative and not (bridge and bridge['candidate']!=name):continue
        seen[verify].add(i);candidates=[]
        for c in p['context']:
            j=c['id'];text=c['text']
            if c['kind']!='narration' or not text.strip():continue
            body=row_narrative_evidence(rows[j]);m=re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',body,re.I)
            if m:q=text[max(0,m.start()-100):min(len(text),m.end()+120)].strip();rank=0
            else:q=text.strip()[:180];rank=1
            if len(q)>=3:candidates.append((rank,abs(j-i),j,q))
        candidates.sort();citations=[{'id':j,'quote':q} for _,_,j,q in candidates[:2]]
        if not any(x[0]==0 for x in candidates) and not verify:missing_name.add(i)
        item=dict(id=i,speaker=name,evidence=citations)
        if bridge and (negative or bridge['candidate']==name):
            if negative:adversarial[i]=bridge['candidate'];item['speaker']=bridge['candidate']
            elif not verify:bridge_ref.add(i)
            item['identity_evidence']=[dict(id=w['id'],quote=w['quote']) for w in bridge['witnesses']]
            a=next((v for v in p.get('anonymous_candidates',[]) if v['target']==i),None)
            if a:
                if not negative and not verify:bridge_direct.add(i)
                item['evidence']=[dict(id=a['evidence_row'],quote=a['quote'])]
            else:
                target=next(t for t in bridge['targets'] if t['id']==i)
                local=next((c for c in p['context'] if c['id']==target['local'][0]['id']),None)
                if local:
                    d=target['local'][0]['descriptor'];pos=local['text'].casefold().find(d.casefold());q=local['text'][max(0,pos-80):pos+len(d)+100].strip()
                    item['evidence']=[dict(id=local['id'],quote=q)]+[v for v in citations if v['id']!=local['id']][:1]
        result.append(item)
    return {'results':result}
after,stats=scene_review(s,rows,endpoint='x',model='x',budget=2000,probe=False,request=provider,chronological=True)
assert ''.join(r.text for r in after)==s
positive_seen={k:len(v) for k,v in seen.items()}
positive_groups=dict(source_groups)
negative=True
if stats.get('identity_authorization_targets',0):
    neg,negstats=scene_review(s,rows,endpoint='x',model='x',budget=2000,probe=False,request=provider,chronological=True)
else:neg,negstats=rows,{}
assert ''.join(r.text for r in neg)==s
print(json.dumps(dict(segments=len(rows),speech_and_thought=sum(r.subtype in ('dialogue','thought') for r in rows),unknown=sum(r.speaker==u for r in rows),seconds=round(elapsed,3),reference=dict(total=len(ref),found=len(labels),match=sum(rows[i].speaker==n for i,n in labels.items()),unknown=sum(rows[i].speaker==u for i in labels),different=sum(rows[i].speaker not in (u,n) for i,n in labels.items())),reference_label_replay=dict(eligible_unknown=len(unknown_refs),reader_attempts=positive_seen[False],author_attempts=positive_seen[True],no_local_name_in_narration=len(missing_name),accepted_labels=sum(after[i].speaker==n for i,n in unknown_refs.items()),bridge_reference_candidates=len(bridge_ref),bridge_direct_reference=len(bridge_direct),bridge_agreements=stats.get('identity_link_agreements',0),bridge_groups=stats.get('identity_authorization_groups',0),bridge_targets=stats.get('identity_authorization_targets',0),bridge_details=stats.get('identity_link_details',[]),adversarial_attempts=len(adversarial),adversarial_accepted=sum(neg[i].speaker==n for i,n in adversarial.items()),adversarial_diagnostics=negstats.get('validation_reasons'),diagnostics=stats.get('validation_reasons'),agreements=stats.get('agreement_outcomes'),provider_calls=stats['calls'],completed_targets=stats['completed_targets'],planned_targets=stats['planned_targets'],source_excerpt_reader_groups=positive_groups[False],source_excerpt_author_groups=positive_groups[True],excerpt_examples=examples),rows=[dict(start=r.start,end=r.end,text=r.text,speaker=r.speaker,method=r.method) for r in rows]),ensure_ascii=False))
'''
def probe(root,source,reference):
    env={**os.environ,'PYTHONPATH':str(root/'src'),'PYTHONUTF8':'1'}
    return json.loads(subprocess.check_output([sys.executable,'-c',PROBE,str(source),str(reference)],cwd=root,env=env,text=True,encoding='utf-8'))
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('baseline',type=Path);p.add_argument('reference',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();source=a.source.resolve();reference=a.reference.resolve()
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        with zipfile.ZipFile(a.baseline) as z:
            for name in z.namelist():
                if not (root/name).resolve().is_relative_to(root.resolve()):raise ValueError('Unsafe ZIP path')
                if '/src/' in name and not name.endswith('/'):z.extract(name,root)
        old=probe(root/'VNVoice',source,reference)
    new=probe(ROOT,source,reference);s=source.read_text(encoding='utf-8-sig');u='Chưa xác định';changes=[]
    assert len(old['rows'])==len(new['rows'])
    for x,y in zip(old.pop('rows'),new.pop('rows')):
        assert (x['start'],x['end'],x['text'])==(y['start'],y['end'],y['text'])
        if x['speaker']!=y['speaker']:
            changes.append(dict(start=x['start'],end=x['end'],text=x['text'],before=x['speaker'],after=y['speaker'],method=y['method'],context_before=s[max(0,x['start']-350):x['start']],context_after=s[x['end']:x['end']+350]))
    result=dict(source_sha256=hashlib.sha256(s.encode()).hexdigest(),characters=len(s),source_preserved=True,model_inference=False,accuracy_measured=False,reference_note='Assistant-created reference labels; replay supplies the answer; adversarial replay deliberately proposes an incorrect retrieved candidate. Mechanical citations and two fake passes do not establish semantic correctness.',O=old,P=new,changes=changes,changes_summary=dict(new=sum(x['before']==u and x['after']!=u for x in changes),withdrawn=sum(x['before']!=u and x['after']==u for x in changes),changed=sum(x['before']!=u and x['after']!=u for x in changes)))
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
