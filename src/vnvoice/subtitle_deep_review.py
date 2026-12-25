"""RC650: bounded content triage and conservative evidence reporting."""
from collections import Counter
from .subtitle_quality import asr_review
from .speech_workspace import SpeechIntervalIndex


def plan_review(cues, spans, duration, locked=(), checked=(), *, limit=32, budget_ms=120000, priorities=None, confirmation=False, routes=None):
    """Rank heuristics, not probabilities. Overlaps are timing issues, not lexical edits."""
    locked, checked = set(locked), set(checked)
    index = SpeechIntervalIndex(spans or ())
    ordered = sorted(range(len(cues)), key=lambda i:(cues[i].start_ms,cues[i].end_ms,i))
    # Content priority must not depend on the table's presentation order.
    issues = Counter(ordered[row-1] for row, severity, _ in asr_review([cues[i] for i in ordered], duration_ms=duration) if severity != 'info')
    overlaps=set(); active=None; end=-1
    for i in ordered:
        c=cues[i]
        if active is not None and c.start_ms < end: overlaps.update((i,active))
        if c.end_ms > end: active,end=i,c.end_ms
    eligible=[]; timing=[]; protected=[]; reasons={}; routed={}
    for i,c in enumerate(cues):
        a,b=c.start_ms,c.end_ms; d=b-a
        if i in locked or getattr(c,'karaoke',False) or '\\k' in c.text.lower(): protected.append(i); continue
        if i in overlaps or not 0<=a<b<=duration or not 200<=d<=25000: timing.append(i); continue
        route=(routes or {}).get(i)
        if route:
            routed[i]=route
            if route=='timing_conflict': timing.append(i)
            continue
        if i in checked: continue
        speech=index.covered_ms(a,b)
        chars=sum(ch.isalnum() for ch in c.text)
        # Long acoustically active regions with little text are worth reviewing first.
        sparse= speech>=1800 and chars*1000/max(1,speech)<2
        score=4*int(sparse)+2*issues[i]+int(not chars)+int(d>=5000)
        extra, labels = (priorities or {}).get(i,(0,()))
        score += extra
        reasons[i] = tuple(labels) + (('speech_text_sparse',) if sparse else ())
        eligible.append((score,i,a,b))
    from .cue_review_context import context_windows
    bounds=context_windows(cues, [(i,a,b) for _,i,a,b in eligible])
    chosen=[]; used=0; decoded=0
    for score,i,a,b in sorted(eligible,key=lambda x:(-x[0],x[2],x[3],x[1])):
        if len(chosen)>=limit: break
        left,right=bounds.get(i,(a,b))
        cost=(right-left)*(2 if confirmation else 1)  # reserve both possible decoder views
        if decoded+cost>budget_ms: continue
        chosen.append((i,a,b)); used+=b-a; decoded+=cost
    return dict(regions=sorted(chosen,key=lambda r:r[1]),remaining=len(eligible)-len(chosen),eligible=len(eligible),timing=timing,protected=protected,seconds=used/1000, decode_seconds=decoded/1000, reasons=reasons,routed=routed)


def evidence_results(cues, regions, results):
    """Reject malformed results, distinguish candidate additions from other changes."""
    from .precision_content import classify
    expected={i for i,_,_ in regions}; out={}
    for i,text in results:
        if type(i) is not int or i not in expected or i in out or not isinstance(text,str): raise ValueError('Kết quả kiểm chứng không hợp lệ.')
        out[i]=classify(cues[i].text,text)
    return out


def plan_evidence_review(cues, spans, duration, locked, checked, stamp, language='auto'):
    from .multi_evidence_recognition import cue_priorities, acoustic_cue_priorities, cue_review_routes, guidance_routes
    from .speech_workspace import speech_map_scope
    from .word_acoustic_audit import audit_words
    try:
        full = tuple(spans) if spans is not None and speech_map_scope(stamp)=='full' else None
    except TypeError:
        full = None
    if full is not None and audit_words([],full,duration) is None:
        full = None
    scoped_stamp=stamp if spans is not None else {}
    typed=guidance_routes(scoped_stamp,cues)
    priorities = cue_priorities(cues,scoped_stamp,language,routes=typed)
    routes=cue_review_routes(cues,scoped_stamp,full,routes=typed)
    for i,(score,labels) in acoustic_cue_priorities(cues,full,duration,language).items():
        old,why = priorities.get(i,(0,()))
        priorities[i] = (min(24,old+score),why+labels)
    return plan_review(cues, full, duration, locked, checked, priorities=priorities,
                       confirmation=True,routes=routes)


def publication_receipt(regions, evidence=None, *, accepted=False, stale=False, mixed=False):
    """Return explicit count/status for a reviewed batch, never certify text."""
    from .workflow_outcome import receipt
    total=len(regions)
    if stale:return receipt('recognition_review','incomplete','not_applied',total=total,reasons=['stale_request'])
    evidence=evidence or {}
    expected={i for i,_,_ in regions}
    if set(evidence)!=expected:
        return receipt('recognition_review','incomplete','not_applied',total=total,done=len(set(evidence)&expected),reasons=['invalid_result'])
    if not accepted and not mixed:
        return receipt('recognition_review','needs_review','not_applied',total=total,done=total,review=total,reasons=['review_declined'])
    unknown=sum(v=='unknown' for v in evidence.values())
    return receipt('recognition_review','incomplete' if unknown else 'needs_review',
                   'reported',total=total,done=total,review=total,
                   reasons=['unresolved_review'] if unknown else ['review_required'])


def listening_rows(cues, details, locked, hints=None):
    """Keep uncertain words audible, with no selectable replacement text."""
    from .review_workspace import ReviewRow
    labels={'unresolved_boundary':'Từ lấn biên. Nghe lại đầu và cuối câu.',
            'unresolved_weak_word':'Có từ độ tin cậy thấp. Nghe lại nguyên ngữ.',
            'unresolved_independent':'Model độc lập chưa thống nhất; nghe đối chiếu.',
            'unresolved_conflict':'Hai lượt chưa thống nhất. Kiểm tra lời gốc.'}
    for i,code in (details or {}).items():
        c=cues[i]
        if i not in locked and not c.karaoke and '\\k' not in c.text.lower():
            hint=(hints or {}).get(i)
            after='Nghe thử • '+hint if hint else 'Giữ nguyên'
            yield ReviewRow(c.start_ms,c.end_ms,c.text,after,labels.get(code,'Chưa đủ bằng chứng'),'listen')
