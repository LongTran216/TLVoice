"""AI-first scene ownership. Open-world named/anonymous identities, blind review.
No automatic label is a trusted prompt anchor. Source and manual roles are immutable.
The verifier checks provenance, not semantic truth; agreements remain suggestions.
"""
from collections import Counter
from dataclasses import replace
import hashlib
import re
import sqlite3
from .story_structure import content_type, narrative_evidence
from .story_memory import SPECIAL, UNKNOWN
from .character_director import plausible_name
from .story_scene_ai import scene_windows, overflow_children, request_scene, check, ContextTooLarge, OutputTooLarge, narrative_context, source_context_mask, budgeted_narrative_windows, uncertainty_first_plan, local_ownership_scope
from .story_ai_checkpoint import Checkpoint, valid_reply
from .story_semantic import service_status

ENGINE='narrative-v2'

from .story_narrative_prompt import instruction  # compatibility export


def target(row):
    return row.kind=='dialogue' and content_type(row) in ('dialogue','thought') and row.review!='confirmed' and row.method!='manual'


def _literal(text,name):
    return re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)',text,re.I)


def _valid_desc(name):
    return bool(3<=len(name)<=65 and len(name.split())<=8 and re.fullmatch(r'[\w\- ]+',name) and
                name.casefold() not in {'hắn','nàng','y','lão','gã','cô','anh','người','nó','ta','tôi','ngươi','bạn','họ','chúng','mình','cô ấy','anh ấy','ông ấy','bà ấy','cậu ấy','người ấy','người đó','ai đó','mọi người','bọn họ'} and
                len(name.split())>=2)


def validate(reply,prompt,rows,source_hash,ledger=None,anonymous=None,source_owners=None):
    """Allow source-grounded new names; do not depend on discovery index.
    Require distinct source witnesses and a narrative ownership witness. A model
    agreement is not a proof; direct grammar conflicts remain pending.
    """
    allowed={r['id']:r for r in prompt['context']}
    targets=set(prompt['targets']); reasons={i:'omitted' for i in targets}; accepted={};seen=set()
    if not valid_reply(reply):return {},{i:'invalid_reply' for i in targets}
    for item in reply['results']:
        i=item['id']
        if i not in targets:continue
        if i in seen:
            accepted.pop(i,None);reasons[i]='duplicate_target';continue
        seen.add(i);name=item.get('speaker');typ=item.get('identity_type','name')
        if name is None or name==UNKNOWN:reasons[i]='abstained';continue
        if name!=name.strip() or name in SPECIAL or typ not in ('name','description'):
            reasons[i]='invalid_identity';continue
        if typ=='name' and (not plausible_name(name) or not name[0].isupper() or not re.fullmatch(r'[\w\- ]+',name)):
            reasons[i]='invalid_identity';continue
        if typ=='description' and not _valid_desc(name):reasons[i]='invalid_identity';continue
        ev=item.get('evidence',[]); citations=[]; named=[]; narrative=[];anchors=[]
        reasons[i]='invalid_citation'
        if not 1<=len(ev)<=3:continue
        for e in ev:
            j,q=e['id'],e['quote']
            if j==i or j not in allowed or not 3<=len(q.strip())<=300 or q not in allowed[j]['text']:break
            entry=allowed[j]
            lo=entry.get('source_offset',0);hi=entry.get('source_end_offset',len(rows[j].text))
            if type(lo) is not int or type(hi) is not int or not 0<=lo<=hi<=len(rows[j].text) or rows[j].text[lo:hi]!=entry['text']:break
            mask=source_context_mask(entry,rows)
            # Reject quoted/attribute text masquerading as a narration witness.
            occurrences=list(re.finditer(re.escape(q),entry['text']))
            match=_literal(q,name)
            if match:named.append(j)
            if any(mask[m.start():m.end()]==q for m in occurrences) and entry['kind']=='narration' and entry['type']=='narration':
                narrative.append(j)
                if match and len(occurrences)==1:
                    anchors.append((j,rows[j].start+entry.get('source_offset',0)+occurrences[0].start()+match.start()))
            citations.append((j,q))
        else:
            if not narrative:reasons[i]='no_ownership_witness';continue
            scope=prompt.get('ownership_scope',{}).get(str(i))
            if scope is not None and not set(narrative).intersection(scope):
                reasons[i]='no_local_ownership_witness';continue
            bridge_used=False
            if not named and typ=='name':
                from .story_identity_authorization import authorize
                bridge_used=authorize(item,prompt,rows,allowed,{j:source_context_mask(e,rows) for j,e in allowed.items()},name,citations,(anonymous or {}).get(i))
            if not named and not bridge_used:reasons[i]='identity_not_cited';continue
            if typ=='description' and not anchors:reasons[i]='description_not_grounded';continue
            if typ=='name' and not anchors and not bridge_used and len(set(j for j,q in citations))<2:
                reasons[i]='identity_not_linked';continue
            witness=(source_owners or {}).get(i)
            if witness and (typ!='name' or name.casefold()!=witness.actor.casefold()):
                reasons[i]='source_owner_conflict';continue
            reading=(ledger or {}).get(i)
            # Existing discovery can miss names or invent weak context. Only
            # explicit conflicting actor evidence is a hard safety veto here.
            if reading and reading.speaker_candidates and (typ!='name' or name not in reading.speaker_candidates):
                reasons[i]='explicit_actor_conflict';continue
            if reading and reading.conflict:reasons[i]='explicit_actor_conflict';continue
            if reading and typ=='name' and name in reading.addressee_candidates and name not in reading.speaker_candidates:
                reasons[i]='addressee_not_speaker';continue
            anon=(anonymous or {}).get(i)
            if anon and not bridge_used:
                desc=anon.label.split(' [chưa rõ tên @',1)[0]
                if typ!='description' or name.casefold()!=desc.casefold() or not any(j==anon.evidence_row and anon.quote in q for j,q in citations):
                    reasons[i]='explicit_anonymous_owner_conflict';continue
            if bridge_used:
                citations.extend((e['id'],e['quote']) for e in item['identity_evidence'])
            if typ=='description':
                # Stable within the same cited occurrence; no implicit merging
                # of generic descriptions across different source anchors.
                anchor=min(anchors,key=lambda a:(abs(a[0]-i),a[1]))[1]
                label=anon.label if anon else f'{name} [chưa rõ tên @{source_hash[:12]}:{anchor}]'
            else:
                label=name
            accepted[i]=(label,citations);reasons[i]='accepted_identity_link' if bridge_used else 'accepted'
    return accepted,reasons


def _review(source,segments,*,endpoint,model,budget=2000,batch_size=12,cancel=None,progress=None,request=request_scene,probe=True,checkpoint=None,cache_identity=None,prepare_cache=None,context_limit=8192,chronological=True,evidence_path=None,memory_project=None,selected_target_ids=None,source_memory=True,semantic_history=True,skip_empty_verification=False):
    """One sequential scene pass plus blind author verification; resumable.
    Preserve previous suggestions on abstention, clearly distinguish AI agreement.
    Prior agreements are speculative reader-only hints, never source evidence.
    """
    rows=[replace(r) for r in segments]
    if ''.join(r.text for r in rows)!=source or any(source[r.start:r.end]!=r.text for r in rows):raise ValueError('Phân đoạn không khớp nguyên văn')
    if context_limit not in (4096,8192):raise ValueError('Context không hợp lệ')
    digest=hashlib.sha256(source.encode()).hexdigest()
    selected=set(selected_target_ids) if selected_target_ids is not None else None
    # Map by object identity: rows are separate dataclass instances; avoid
    # equality-based indexing and preserve explicit user target selection.
    row_ids={id(r):i for i,r in enumerate(rows)}
    def in_scope(r):return target(r) and (selected is None or row_ids[id(r)] in selected)
    scoped_ids={i for i,r in enumerate(rows) if in_scope(r)}
    total_eligible=sum(target(r) for r in rows)
    eligible=len(scoped_ids)
    max_chars=2000 if context_limit==4096 else 5200
    max_targets=max(1,min(4 if context_limit==4096 else 12,int(batch_size)))
    limit=max(0,min(2000,int(budget)))
    original_order=list(scene_windows(rows,max_chars=max_chars,max_targets=max_targets,target_filter=in_scope))
    all_planned=sum(len(t) for a,b,t in original_order)
    windows,planning=uncertainty_first_plan(rows,max_chars,max_targets,limit,target_filter=in_scope,chronological=chronological)
    stats=dict(engine=ENGINE,eligible=eligible,planned_targets=sum(len(t) for a,b,t in windows),calls=0,cached_calls=0,submitted=0,accepted=0,changed=0,failed=False,rejected=0,verified_agreements=0,completed_groups=0,completed_targets=0,remaining_groups=len(windows),total_groups=len(windows),planned_groups=len(windows),anonymous_accepted=0,overflow_unprocessed_targets=0,overflow_replanned_groups=0,validation_reasons={'reader':{},'author':{}},agreement_outcomes={},diagnostics=[],skipped_targets=eligible-all_planned,selected_scope=selected_target_ids is not None)
    check(cancel)
    stats['completed_target_ids']=[]
    stats['planning']=planning
    stats['outside_scope_targets']=total_eligible-eligible
    stats['oversize_target_ids']=sorted(scoped_ids-{i for _,_,ids in original_order for i in ids})
    stats['oversize_targets']=len(stats['oversize_target_ids'])
    stats['verification_skipped_empty_reader']=0
    stats['budget_deferred_groups']=0
    stats['budget_deferred_targets']=0
    stats['groups_skipped_no_ownership']=0
    stats['context_recovered_groups']=0
    stats['targets_skipped_no_ownership']=0
    stats['remaining_targets']=eligible
    stats['budget_priority_reordered']=windows!=original_order
    from .story_dynamic_identity import is_provisional
    stats['priority_unresolved_planned']=sum(rows[i].speaker==UNKNOWN or is_provisional(rows[i].speaker) for _,_,ids in windows[:limit//2] for i in ids)
    stats['unknown_before']=sum(rows[i].speaker==UNKNOWN for i in scoped_ids)
    stats['output_overflow_groups']=0
    stats['edge_context_groups']=0;stats['edge_context_rows']=0
    stats['local_ownership_scope_targets']=0;stats['local_ownership_scope_empty']=0
    context_chars=2000 if context_limit==4096 else 5200
    from .story_unified import CharacterIndex
    from .story_reader_author import collect
    index=CharacterIndex(rows,{},cancel,include_anchors=False)
    ledger=collect(rows,index,cancel,grounded=True)
    from .story_source_ownership import unopposed, expand_source_index
    source_owners=unopposed(rows,index,cancel)
    stats['source_owner_witnesses']=len(source_owners)
    # Broaden retrieval, not the independent hard-veto ledger. New names are
    # source-grounded candidates, never automatic aliases or user confirmations.
    index,source_names=expand_source_index(index,source_owners)
    stats['source_registry_names']=len(index.names)
    stats['source_registry_new_names']=sorted(source_names.values())
    stats['source_role_hint_groups']=0
    stats['source_role_hint_targets']=0
    from bisect import bisect_right
    starts=[r.start for r in rows]
    from .story_identity_graph import IdentityGraph
    from .story_identity_authorization import IdentityAuthorization
    from .story_dynamic_identity import source_descriptor_evidence
    graph=IdentityGraph(rows,index,cancel) if source_memory else None
    authorization=IdentityAuthorization(graph,cancel) if graph else None
    anonymous={e.row:e for e in source_descriptor_evidence(rows,index,cancel) if target(rows[e.row]) and not (ledger.get(e.row) and (ledger[e.row].conflict or ledger[e.row].speaker_candidates))}
    # Explicit local naming paths are not anonymous vetoes. They are separately
    # backed by the original source, not by a prior assigned speaker.
    if graph:
        anonymous={i:e for i,e in anonymous.items() if len({n for n,_ in graph.paths(e.label.split(' [chưa rõ tên @',1)[0].casefold(),e.anchor)})!=1}
    stats.update(identity_source_groups=0,identity_authorization_groups=0,identity_authorization_targets=0,identity_link_agreements=0,disk_evidence_rows=0,disk_memory_groups=0,semantic_hypotheses_saved=0,semantic_memory_groups=0,disputed_prior_roles=0)
    disk=None
    if source_memory and windows and evidence_path is not None:
        from .story_disk_evidence import DiskEvidence
        try:
            disk=DiskEvidence(evidence_path,source,rows,ledger,cancel)
            stats['disk_evidence_rows']=disk.count
            if semantic_history and chronological:disk.reset_hypotheses()
        except (OSError,sqlite3.Error,ValueError):stats['disk_memory_error']=True
    from .story_inference_session import StoryInferenceSession
    stats.update(service_deferred_groups=0,service_deferred_targets=0,service_request_failures=0)
    session=StoryInferenceSession(stats=stats,source_hash=digest,endpoint=endpoint,model=model,
        limit=limit,cancel=cancel,request=request,probe=probe,service_status=service_status,check=check,
        context_error=ContextTooLarge,budget_error=_Budget,checkpoint=checkpoint,cache_identity=cache_identity,
        prepare_cache=prepare_cache,has_work=bool(windows),cache_factory=Checkpoint)
    def phase(prompt,verify):
        reply=session.reply(prompt,verify)
        answers,reasons=validate(reply,prompt,rows,digest,ledger,anonymous,source_owners)
        counts=stats['validation_reasons']['author' if verify else 'reader']
        for reason in reasons.values():counts[reason]=counts.get(reason,0)+1
        return answers,reasons,reply
    k=0;trimmed=set()
    stats['memory_trimmed_groups']=0
    reduced=set()
    while k<len(windows):
        a,b,ids=windows[k]
        try:
            check(cancel)
            context=narrative_context(rows,a,b,ids,context_chars if (a,b,tuple(ids)) not in reduced else 0)
            recovered=False
            if skip_empty_verification and (a,b,tuple(ids)) not in reduced:
                from .story_scene_ai import recover_ownership_context
                if any(not v for v in local_ownership_scope(rows,context,ids).values()):
                    expanded=recover_ownership_context(rows,context,ids,context_chars)
                    recovered=len(expanded)>len(context)
                    context=expanded
            visible={e['id']:e for e in context}
            prompt=dict(engine=ENGINE,context=context,targets=ids)
            # Supply a bounded reference to the original narration, not a
            # duplicated excerpt or a previous model prediction.
            role_hints=[]
            for j in ids:
                w=source_owners.get(j)
                if not w:continue
                n=bisect_right(starts,w.start)-1
                if n not in visible or w.end>rows[n].end or rows[n].kind!='narration':continue
                if w.quote not in visible[n]['text']:continue
                if rows[n].text[w.start-rows[n].start:w.end-rows[n].start]!=w.quote:continue
                role_hints.append(dict(target=j,candidate=w.actor,id=n,start=w.start,end=w.end))
            if role_hints:prompt['source_role_hints']=role_hints[:(3 if context_limit==4096 else 6)]
            # Explicit source-derived owner witnesses may bridge a run boundary;
            # no prior model label or distant identity hypothesis qualifies.
            scope=local_ownership_scope(rows,context,ids)
            for hint in role_hints:
                scope[hint['target']]=sorted(set(scope[hint['target']]+[hint['id']]))
            # Avoid a hard veto on incomplete context: empty scope gives the
            # model no local witness and requires abstention.
            prompt['ownership_scope']={str(j):v for j,v in scope.items()}
            anon_hints=[dict(target=j,label=anonymous[j].label,evidence_row=anonymous[j].evidence_row,quote=anonymous[j].quote) for j in ids if j in anonymous and anonymous[j].evidence_row in visible and anonymous[j].quote in visible[anonymous[j].evidence_row]['text']]
            if anon_hints:
                prompt['anonymous_candidates']=anon_hints
                for hint in anon_hints:
                    key=str(hint['target'])
                    prompt['ownership_scope'][key]=sorted(set(prompt['ownership_scope'][key]+[hint['evidence_row']]))
            bridges=authorization.candidates(ids,a,b,limit=1 if context_limit==4096 else 2) if authorization else []
            if bridges:
                for bridge in bridges:
                    for t in bridge['targets']:t['direct_owner_anchor']=any(h['target']==t['id'] for h in anon_hints)
                prompt['identity_authorizations']=bridges
            excerpts=graph.source_excerpts(a,b,graph.hints(a,b,limit=1 if context_limit==4096 else 3),graph.event_hints(ids,limit=1 if context_limit==4096 else 2),max_chars=220 if context_limit==4096 else 600) if graph else []
            if excerpts:prompt['identity_source_excerpts']=excerpts
            if disk and ids[0] in ledger:
                names=set().union(*(index.mentions(r['text']) for r in context))
                try:
                    hints=disk.hints(context[0]['id'],ledger[ids[0]].scene,names,before_offset=rows[context[0]['id']].start+context[0].get('source_offset',0),max_chars=400 if context_limit==4096 else 850)
                    if hints:prompt['historical_evidence']=hints
                except (OSError,sqlite3.Error,ValueError):stats['disk_memory_error']=True
            if disk and semantic_history and chronological and ids[0] in ledger:
                try:
                    guesses=disk.hypothesis_hints(ids[0],ledger[ids[0]].scene,names,before_offset=rows[ids[0]].start,max_items=3,max_chars=350 if context_limit==4096 else 650,allow_recent=True)
                    if guesses:prompt['prior_hypotheses']=guesses
                except (OSError,sqlite3.Error,ValueError):stats['disk_memory_error']=True
            if (a,b,tuple(ids)) in trimmed:
                for key in ('historical_evidence','identity_source_excerpts','prior_hypotheses','source_role_hints'):prompt.pop(key,None)
            if progress:progress(k,len(windows),f'Đọc hiểu cảnh {k+1}/{len(windows)} · {stats["calls"]} lượt mới')
            if skip_empty_verification and all(not prompt['ownership_scope'][str(i)] for i in ids):
                # The validator requires a local ownership witness for every
                # accepted result. Empty scope makes agreement impossible.
                first,second={},{}
                fr={i:'no_local_ownership_witness' for i in ids};sr={}
                raw1=raw2={'results':[]}
                stats['groups_skipped_no_ownership']+=1
                stats['targets_skipped_no_ownership']+=len(ids)
            else:
                first,fr,raw1=phase(prompt,False)
                check(cancel)
                # Both passes see the same targets; no leakage via a selected subset.
                author_prompt={k:v for k,v in prompt.items() if k!='prior_hypotheses'}
                if skip_empty_verification and not first:
                    # No candidate can satisfy the existing two-pass acceptance gate.
                    # Preserve all targets and abstention outcomes; do not invent author evidence.
                    second,sr,raw2={}, {}, {'results': []}
                    stats['verification_skipped_empty_reader']+=1
                else:
                    second,sr,raw2=phase(author_prompt,True)
            check(cancel)
        except (ContextTooLarge,OutputTooLarge) as exc:
            if isinstance(exc,OutputTooLarge):stats['output_overflow_groups']+=1
            # Optional remote context must not force the local scene to split.
            # Retry both blind phases with the same smaller prompt.
            if isinstance(exc,ContextTooLarge) and (a,b,tuple(ids)) not in trimmed and any(key in prompt for key in ('historical_evidence','identity_source_excerpts','prior_hypotheses','source_role_hints')):
                trimmed.add((a,b,tuple(ids)));stats['memory_trimmed_groups']+=1;continue
            if isinstance(exc,ContextTooLarge) and (a,b,tuple(ids)) not in reduced and any(e['id']<a or e['id']>=b for e in context):
                reduced.add((a,b,tuple(ids)));continue
            children=overflow_children(a,b,ids) if isinstance(exc,ContextTooLarge) or len(ids)>1 else []
            if children:
                reduced.update((x,y,tuple(t)) for x,y,t in children)
                windows[k:k+1]=children;stats['overflow_replanned_groups']+=1
                stats['total_groups']=stats['planned_groups']=len(windows);continue
            stats['overflow_unprocessed_targets']+=len(ids);stats['failed']=True;k+=1;continue
        except _ServiceUnavailable as exc:
            stats.update(failed=True,message=str(exc),error_type=type(exc).__name__)
            stats['service_deferred_groups']+=1
            stats['service_deferred_targets']+=len(ids);k+=1;continue
        except _Budget:
            stats['budget_exhausted']=True
            # Continue bounded preflight and cached work without spending calls.
            # Deferred groups remain incomplete and eligible for resume.
            stats['budget_deferred_groups']+=1
            stats['budget_deferred_targets']+=len(ids);k+=1;continue
        except InterruptedError:
            stats['cancelled']=True;break
        except ModelIntegrityError:
            raise
        except (OSError,ValueError,KeyError,TypeError,IndexError,RuntimeError) as e:
            stats.update(failed=True,terminal_error=True,error_type=type(e).__name__,message=str(e));break
        stats['context_recovered_groups']+=int(recovered)
        edge_rows=sum(e['id']<a or e['id']>=b for e in context)
        stats['edge_context_groups']+=int(bool(edge_rows));stats['edge_context_rows']+=edge_rows
        stats['local_ownership_scope_targets']+=sum(bool(v) for v in prompt['ownership_scope'].values())
        stats['local_ownership_scope_empty']+=sum(not v for v in prompt['ownership_scope'].values())
        stats['source_role_hint_groups']+=int(bool(prompt.get('source_role_hints')))
        stats['source_role_hint_targets']+=len(prompt.get('source_role_hints',[]))
        stats['identity_source_groups']+=int(bool(prompt.get('identity_source_excerpts')))
        stats['identity_authorization_groups']+=int(bool(prompt.get('identity_authorizations')))
        stats['identity_authorization_targets']+=sum(len(x['targets']) for x in prompt.get('identity_authorizations',[]))
        stats['disk_memory_groups']+=int(bool(prompt.get('historical_evidence')))
        stats['semantic_memory_groups']+=int(bool(prompt.get('prior_hypotheses')))
        stats['submitted']+=len(ids)
        # Index raw replies once per group, preserving duplicate evidence for audit.
        raw_indexes=[]
        for raw in (raw1,raw2):
            by_id={}
            for item in raw['results']:
                by_id.setdefault(item['id'],[]).append(item)
            raw_indexes.append(by_id)
        for i in ids:
            reason='reader_not_accepted' if i not in first else 'author_not_accepted' if i not in second else 'different_speaker' if first[i][0].casefold()!=second[i][0].casefold() else 'agreed'
            stats['agreement_outcomes'][reason]=stats['agreement_outcomes'].get(reason,0)+1
            before=rows[i].speaker
            if reason=='agreed':
                name=first[i][0];stats['verified_agreements']+=1
                stats['identity_link_agreements']+=int(fr.get(i)=='accepted_identity_link' and sr.get(i)=='accepted_identity_link')
                stats['accepted']+=int(before!=name);stats['changed']+=int(before not in (name,UNKNOWN))
                if not rows[i].subtype:rows[i].subtype=content_type(rows[i])
                rows[i].speaker=name;rows[i].method='semantic-narrative-v2';rows[i].review='suggested'
                stats['anonymous_accepted']+=int('[chưa rõ tên @' in name)
                if disk and semantic_history and chronological and i in ledger:
                    try:
                        if disk.record_agreement(rows,i,ledger[i].scene,name,first[i][1]+second[i][1]):stats['semantic_hypotheses_saved']+=1
                    except (OSError,sqlite3.Error,ValueError):stats['disk_memory_error']=True
            else:
                stats['rejected']+=1
                if reason=='different_speaker':
                    # Two admissible but incompatible conclusions: never silently
                    # display the old automatic role as if it was verified.
                    stats['disputed_prior_roles']+=int(before!=UNKNOWN)
                    rows[i].speaker=UNKNOWN;rows[i].method='semantic-narrative-conflict';rows[i].review='pending'
            stats['diagnostics'].append(dict(id=i,start=rows[i].start,end=rows[i].end,previous=before,final=rows[i].speaker,reader=fr.get(i),author=sr.get(i),outcome=reason,reader_raw=raw_indexes[0].get(i,[]),author_raw=raw_indexes[1].get(i,[])))
        stats['completed_groups']+=1;stats['completed_targets']+=len(ids);stats['completed_target_ids'].extend(ids);k+=1
        stats['remaining_targets']=eligible-stats['completed_targets']
    stats['remaining_groups']=len(windows)-stats['completed_groups']
    return finish_story(stats, segments, rows, scoped_ids, progress=progress)


from functools import wraps

@wraps(_review)
def review(source,segments,**options):
    # Preflight cancellation or runtime failure before the first group must
    # retain the baseline and report the selected scope, not fake completion.
    if options.get('selected_target_ids') is not None:options['selected_target_ids']=tuple(options['selected_target_ids'])
    try:
        return _review(source,segments,**options)
    except InterruptedError as exc:
        return _early_outcome(segments,options,exc,cancelled=True)


def _early_outcome(rows,options,exc,cancelled=False):
    selected=options.get('selected_target_ids')
    scope={i for i,r in enumerate(rows) if target(r) and (selected is None or i in selected)}
    stats=dict(engine=ENGINE,eligible=len(scope),planned_targets=0,completed_targets=0,
               calls=0,verified_agreements=0,failed=not cancelled,cancelled=cancelled,
               terminal_error=not cancelled,message=str(exc))
    return finish_story(stats,rows,rows,scope,progress=options.get('progress'))


review.__name__ = "review"

class _Budget(Exception):pass
from .task_outcome import ServiceDeferred as _ServiceUnavailable, finish_story, ModelIntegrityError


def analyze_offline_project(text,project,*,chapter_id,confirmed=(),cancel=None,progress=None):
    """Offline-only results use the same GUI/audit outcome without invoking AI."""
    from .character_director import analyze_story_project
    rows=analyze_story_project(text,project,chapter_id=chapter_id,confirmed=confirmed,cancel=cancel,progress=progress)
    scope={i for i,r in enumerate(rows) if target(r)}
    stats=dict(engine='offline',eligible=len(scope),planned_targets=len(scope),
               completed_targets=len(scope),completed_target_ids=sorted(scope),calls=0,
               verified_agreements=0,failed=False)
    return finish_story(stats,rows,rows,scope,progress=progress)


def analyze_project(text,project,*,chapter_id,confirmed=(),cancel=None,progress=None,**options):
    """One worker action from original text to AI suggestions. Offline baseline
    is never presented as AI output when the runtime cannot start."""
    from .character_director import analyze_story_project
    from .local_ai_runtime import managed_review
    rows=analyze_story_project(text,project,chapter_id=chapter_id,confirmed=confirmed,cancel=cancel,progress=progress)
    from .story_ai_checkpoint import checkpoint_path
    adaptive=options.pop('adaptive_budget',False)
    if adaptive:
        from .story_ai_presets import adaptive_budget
        from .story_dynamic_identity import is_provisional
        context=options.get('context',8192)
        params=dict(max_chars=2000 if context==4096 else 5200,max_targets=max(1,min(4 if context==4096 else 12,int(options.get('batch_size',12)))))
        groups=list(scene_windows(rows,**params,target_filter=target))
        pending=sum(any(rows[i].speaker==UNKNOWN or is_provisional(rows[i].speaker) for i in ids) for _,_,ids in groups)
        options['budget']=adaptive_budget(len(groups),pending)
        options.setdefault('skip_empty_verification',True)
    options.setdefault('evidence_path',checkpoint_path(project,chapter_id).with_suffix('.narrative-v2.evidence.sqlite3'))
    try:out,stats=managed_review(text,rows,narrative_v2=True,cancel=cancel,progress=progress,**options)
    except InterruptedError as exc:
        out,stats=_early_outcome(rows,dict(options,progress=progress),exc,cancelled=True)
    except (OSError,ValueError,RuntimeError) as exc:
        out,stats=_early_outcome(rows,dict(options,progress=progress),exc)
    if adaptive:stats['adaptive_call_budget']=options['budget']
    if options.get('checkpoint') is not None:
        from pathlib import Path
        import json,os,tempfile
        path=Path(options['checkpoint']).with_suffix('.last-report.json')
        tmp=None
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=path.parent,delete=False) as f:
                tmp=Path(f.name);json.dump(dict(source_sha256=hashlib.sha256(text.encode()).hexdigest(),**stats),f,ensure_ascii=False,indent=2)
            os.replace(tmp,path);stats['report_path']=str(path)
        except (OSError,ValueError,TypeError):stats['report_error']=True
        finally:
            if tmp and tmp.exists():
                try:tmp.unlink()
                except OSError:pass
    return out,stats
