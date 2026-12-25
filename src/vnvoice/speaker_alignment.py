"""Conservative word-level speaker split proposals; no translation guessing."""
from dataclasses import dataclass, replace
from bisect import bisect_left, bisect_right
from collections import Counter
from .speaker_quality import assess_cues, SpeakerTurnIndex
from .video_tools import Cue
from .task_runtime import TaskCancelled

@dataclass(frozen=True)
class SplitProposal:
    row: int
    parts: tuple
    speakers: tuple


def compact(text):
    return ''.join(str(text).split())


def safe_context(cues, i):
    """Shared bounded context for candidate selection and word matching."""
    c=cues[i]
    return (max(0,c.start_ms-250,(cues[i-1].end_ms+c.start_ms)//2 if i else 0),
            min(c.end_ms+250,(c.end_ms+cues[i+1].start_ms)//2 if i+1<len(cues) else c.end_ms+250))


def propose_splits(cues, words, turns, locked=(), cancel=None, *, selected=None, diagnostics=None, punctuation=False, adaptive=False, review_assigned=False):
    """Require unique verbatim word coverage and clean, sequential speaker evidence.

    Labels from the fresh diarization are diagnostic only, not stable identities.
    Preserve the original text exactly, including spacing and punctuation.
    """
    if cancel is not None and cancel.is_set(): raise TaskCancelled("Đã hủy đồng bộ lời thoại")
    locked=set(locked)
    review_assigned = bool(review_assigned and selected is not None)
    selected=set(range(len(cues))) if selected is None else set(selected)
    def reject(reason):
        if diagnostics is not None: diagnostics[reason] += 1
    normalize = dialogue_text if punctuation else compact
    if any(a.start_ms>b.start_ms for a,b in zip(cues,cues[1:])): return []
    words=sorted((w for w in words if 0<=w.start_ms<w.end_ms and compact(w.text)), key=lambda w:(w.start_ms,w.end_ms))
    starts=[w.start_ms for w in words]
    prefix_end=[]
    for w in words: prefix_end.append(max(w.end_ms,prefix_end[-1] if prefix_end else 0))
    turns=list(turns)
    index=SpeakerTurnIndex(turns)
    # Only evaluate matched words, not the entire ASR transcript.
    word_assessments={}
    from functools import lru_cache
    @lru_cache(maxsize=4096)
    def token_at(j):
        return normalize(words[j].text)
    result=[]
    for i,c in enumerate(cues):
        if cancel is not None and cancel.is_set(): raise TaskCancelled('Đã hủy đồng bộ lời thoại')
        if i not in selected: continue
        if i in locked or c.karaoke or '\\k' in c.text.lower() or (not review_assigned and c.speaker.strip() not in ('','Chưa rõ','Chưa xác định','Chưa rõ · Chưa xác định')):
            reject('protected'); continue
        if not 0<=c.start_ms<c.end_ms or c.end_ms-c.start_ms>30000: reject('duration'); continue
        if (i and cues[i-1].end_ms>c.start_ms) or (i+1<len(cues) and cues[i+1].start_ms<c.end_ms): reject('neighbor'); continue
        lo,hi=bisect_left(starts,c.start_ms),bisect_left(starts,c.end_ms)
        if adaptive:
            # Search contiguous words around the cue, not proportional text cuts.
            # Never expand across a neighboring caption; reject repeated matches.
            left,right=safe_context(cues,i)
            matches=[]
            target=normalize(c.text)
            begin=bisect_left(starts,left); stop=bisect_left(starts,right)
            for a in range(begin,stop):
                if cancel is not None and cancel.is_set(): raise TaskCancelled('Đã hủy đồng bộ lời thoại')
                if words[a].start_ms>=c.end_ms: break
                offset=0
                for b in range(a,min(stop,a+300)):
                    w=words[b]; token=token_at(b)
                    if not token or w.end_ms>right: break
                    if b>a and not 0<=w.start_ms-words[b-1].end_ms<=650: break
                    if not target.startswith(token,offset): break
                    offset+=len(token)
                    if offset==len(target):
                        if b>a and w.end_ms>c.start_ms: matches.append((a,b+1))
                        break
                if len(matches)>1: break
            if len(matches)!=1: reject('ambiguous_text' if matches else 'boundary_or_text'); continue
            lo,hi=matches[0]
        elif lo and prefix_end[lo-1]>c.start_ms: reject('boundary'); continue
        pool=words[lo:hi]
        if len(pool)<2 or len(pool)>300 or (not adaptive and any(w.end_ms>c.end_ms for w in pool)): reject('word_coverage'); continue
        if any(b.start_ms<a.end_ms or b.start_ms-a.end_ms>650 for a,b in zip(pool,pool[1:])): reject('word_timing'); continue
        tokens=[token_at(j) for j in range(lo,hi)]
        if not all(tokens) or ''.join(tokens)!=normalize(c.text) or (punctuation and any(ch.isdigit() for ch in c.text) and ''.join(compact(w.text) for w in pool)!=compact(c.text)): reject('text_mismatch'); continue
        # Reject conflicting diarization even when the overlap lies between words.
        if adaptive:
            span_start=min(c.start_ms,pool[0].start_ms); span_end=max(c.end_ms,pool[-1].end_ms)
            overlap=assess_cues([Cue(span_start,span_end,c.text)],index)[0].overlap
            if overlap and not transition_overlap_only(pool,index.intersecting(span_start,span_end),span_start,span_end): reject('speaker_overlap'); continue
        elif assess_cues([c],index)[0].overlap: reject('speaker_overlap'); continue
        missing=[j for j in range(lo,hi) if j not in word_assessments]
        for j,a in zip(missing,assess_cues([Cue(words[j].start_ms,words[j].end_ms,words[j].text) for j in missing],index,conservative=True)):
            word_assessments[j]=a
        assessments=[word_assessments[j] for j in range(lo,hi)]
        if any(a.ambiguous or a.overlap or a.alternatives or a.score is None or a.score<.70 for a in assessments): reject('weak_speaker'); continue
        groups=[]
        for j,a in enumerate(assessments):
            if groups and groups[-1][0]==a.speaker: groups[-1][2]=j+1
            else: groups.append([a.speaker,j,j+1])
        if not 2<=len(groups)<=6: reject('speaker_groups'); continue
        # Map exact non-whitespace token boundaries back to the original caption.
        positions=[j for j,ch in enumerate(c.text) if normalize(ch)]
        offsets=[0]
        for token in tokens: offsets.append(offsets[-1]+len(token))
        parts=[]
        for speaker,a,b in groups:
            start,end=pool[a].start_ms,pool[b-1].end_ms
            left=0 if a==0 else positions[offsets[a]]
            right=len(c.text) if b==len(pool) else positions[offsets[b]]
            text=c.text[left:right]
            if end-start<300 or (len(compact(text))<2 and not (adaptive and len(dialogue_text(text))==1 and '\u4e00'<=dialogue_text(text)<='\u9fff' and min(x.score for x in assessments[a:b])>=.90)): break
            parts.append(replace(c,start_ms=start,end_ms=end,text=text,speaker=''))
        if len(parts)==len(groups) and ''.join(p.text for p in parts)==c.text:
            result.append(SplitProposal(i,tuple(parts),tuple(g[0] for g in groups)))
        else: reject('short_part')
    return result


def transition_overlap_only(words, turns, start, end):
    """Accept tiny annotation conflicts only in a word-free interword gap.

    This does not classify actual simultaneous speech. Any word intersection,
    long conflict or conflict outside a verified gap remains protected.
    """
    spans=sorted((max(start,t.start_ms),min(end,t.end_ms),t.speaker)
                 for t in turns if t.end_ms>start and t.start_ms<end and t.end_ms>t.start_ms)
    if len({label for _,_,label in spans}) < 2:
        return False
    gaps=[(a.end_ms,b.start_ms) for a,b in zip(words,words[1:]) if a.end_ms<b.start_ms]
    # Word pools are ordered and non-overlapping in propose_splits.
    # Retain the general behavior for callers with unordered gaps.
    ordered = all(a[1] <= b[0] for a,b in zip(gaps,gaps[1:]))
    gap_starts = [a for a,_ in gaps]
    def inside_gap(x, finish):
        if not ordered:
            return any(g<=x<finish<=h for g,h in gaps)
        j = bisect_right(gap_starts,x)-1
        return j>=0 and finish<=gaps[j][1]
    # For each start, only the longest intersection with an earlier
    # different speaker matters: every shorter intersection is contained in it.
    # Retain the two greatest ends with distinct labels, in descending order.
    found=False
    best=[]
    for x,y,label in spans:
        other_end=next((finish for finish,other in best if other!=label),x)
        finish=min(y,other_end)
        if finish>x:
            found=True
            if finish-x>120 or not inside_gap(x,finish): return False
        previous=next((finish for finish,other in best if other==label),y)
        best=[(finish,other) for finish,other in best if other!=label]
        best.append((max(y,previous),label))
        best.sort(key=lambda pair:pair[0],reverse=True)
        best=best[:2]
    return found


def analyze(source,cues,locked,language,model,beam,sensitivity,count,backend,progress=None,cancel=None):
    from .subtitle_ai import transcribe_video
    from .speaker_diarization import diarize_video
    from .asr_runtime import phase_progress
    words=transcribe_video(source,language,model,beam,sensitivity,return_words=True,progress=phase_progress(progress,0,550),cancel=cancel)
    if cancel is not None and cancel.is_set(): raise TaskCancelled('Đã hủy đồng bộ lời thoại')
    turns=diarize_video(source,num_speakers=count,backend=backend,cues=[(c.start_ms,c.end_ms) for c in cues],progress=phase_progress(progress,550,950),cancel=cancel)
    result=propose_splits(cues,words,turns,locked,cancel)
    if progress: progress(1000,1000,'Hoàn tất đề xuất tách câu')
    return result


# Only sentence punctuation is ignored; retain lexical punctuation, digits and symbols.
_DIALOGUE_PUNCT = frozenset('，。！？；、!?;')
def dialogue_text(text):
    return ''.join(ch for ch in str(text) if not ch.isspace() and ch not in _DIALOGUE_PUNCT)

@dataclass(frozen=True)
class SplitReview:
    proposals: tuple
    reasons: dict
    checked: int
    asr_used: bool
    regional_count: int = 0
    fallback_count: int = 0
    deferred_count: int = 0
    unattempted_rows: tuple = ()
    unresolved_rows: tuple = ()


def resolve_locked_roles(cues, turns, locked):
    """Map task-local clusters only through two disjoint, strong locked anchors.

    Conflicting one-to-many or many-to-one links invalidate both sides. A
    diarization label by itself never identifies a persisted character.
    """
    from collections import defaultdict
    rows = sorted({i for i in locked if 0 <= i < len(cues)})
    rows = [i for i in rows if cues[i].end_ms-cues[i].start_ms >= 600
            and cues[i].speaker.strip() and not any(flag in cues[i].speaker.casefold() for flag in ('chưa rõ','chưa xác định'))]
    links = defaultdict(list)
    reverse = defaultdict(set)
    for i, a in zip(rows, assess_cues([cues[i] for i in rows], turns, conservative=True)):
        if a.ambiguous or a.overlap or a.alternatives or a.score is None or a.score < .90:
            continue
        role = cues[i].speaker
        links[a.speaker].append((role, cues[i].start_ms, cues[i].end_ms))
        reverse[role].add(a.speaker)
    result = {}
    for cluster, evidence in links.items():
        roles = {role for role, _, _ in evidence}
        if len(roles) != 1: continue
        role = next(iter(roles))
        if len(reverse[role]) != 1: continue
        intervals = sorted((a,b) for _,a,b in evidence)
        if len(intervals) >= 2 and min(b for _,b in intervals) <= max(a for a,_ in intervals):
            result[cluster] = role
    return result


def bind_split_roles(proposals, mapping):
    """All or none per split; unresolved clusters remain unassigned."""
    return [replace(p, parts=tuple(replace(part,speaker=mapping[label])
                for label,part in zip(p.speakers,p.parts)))
            if len(p.speakers)==len(p.parts) and all(label in mapping for label in p.speakers)
            else p for p in proposals]


def continuation_scope(previous, key):
    """Resume only an unchanged, unselected review in this session."""
    if previous is not None and previous[0] == key and previous[1]:
        return tuple(previous[1])
    return None


def remap_pending_rows(rows, applied):
    """Shift untouched rows after approved splits; reject overlapping scope."""
    rows=tuple(rows)
    shifts=sorted((p.row,len(p.parts)-1) for p in applied)
    if any(delta<1 for _,delta in shifts) or len({i for i,_ in shifts})!=len(shifts):
        raise ValueError('Đề xuất tách câu không hợp lệ')
    replaced={i for i,_ in shifts}
    if replaced.intersection(rows):
        raise ValueError('Vùng chưa kiểm chứng trùng câu đã tách')
    boundaries = [row for row,_ in shifts]
    totals = [0]
    for _,delta in shifts:
        totals.append(totals[-1]+delta)
    return tuple(i+totals[bisect_left(boundaries,i)] for i in rows)

def analyze_review(source,cues,locked,language,model,beam,sensitivity,count,backend,progress=None,cancel=None,*,selected=None,checkpoint_dir=None,regional=False,adaptive=False,review_assigned=False,allow_full_fallback=True, alignment_evidence=None, split_clusters=None):
    """Diarization first; skip Whisper entirely if no eligible multi-speaker cue."""
    from .subtitle_ai import transcribe_video
    from .speaker_diarization import diarize_video
    from .asr_runtime import phase_progress
    def check():
        if cancel is not None and cancel.is_set(): raise TaskCancelled('Đã hủy đồng bộ lời thoại')
    check()
    scope=set(range(len(cues))) if selected is None else set(selected) & set(range(len(cues)))
    # Assigned labels may be reviewed only in an explicit selected scope.
    review_assigned = bool(review_assigned and selected is not None)
    reasons=Counter(); candidates=set(); locked=set(locked)
    for i in scope:
        c=cues[i]
        if i in locked or c.karaoke or '\\k' in c.text.lower() or (not review_assigned and c.speaker.strip() not in ('','Chưa rõ','Chưa xác định','Chưa rõ · Chưa xác định')): reasons['protected']+=1
        elif not 0<=c.start_ms<c.end_ms or c.end_ms-c.start_ms>30000: reasons['duration']+=1
        elif (i and cues[i-1].end_ms>c.start_ms) or (i+1<len(cues) and cues[i+1].start_ms<c.end_ms): reasons['neighbor']+=1
        else: candidates.add(i)
    if candidates and any(a.start_ms>b.start_ms for a,b in zip(cues,cues[1:])):
        reasons['unsorted']+=len(candidates); candidates.clear()
    if candidates:
        options = {}
        if checkpoint_dir is not None: options["pcm_checkpoint_dir"] = checkpoint_dir
        if split_clusters is not None: options["split_clusters"] = split_clusters
        turns=list(diarize_video(source,num_speakers=count,backend=backend,cues=[(c.start_ms,c.end_ms) for c in cues],progress=phase_progress(progress,0,450),cancel=cancel,**options))
        check()
        indices=sorted(candidates)
        index=SpeakerTurnIndex(turns)
        core=assess_cues([cues[i] for i in indices],index)
        # A transition just outside the old cue must not be discarded before
        # word matching has a chance to recover its true boundary.
        contextual=assess_cues([Cue(*safe_context(cues,i),cues[i].text) for i in indices],index) if adaptive else core
        for i,a,ctx in zip(indices,core,contextual):
            if adaptive and not a.alternatives and ctx.alternatives:
                continue  # candidate only; final word-level checks remain mandatory
            if a.overlap and not (adaptive and a.alternatives): reasons['speaker_overlap']+=1; candidates.remove(i)
            elif not a.alternatives:
                if adaptive:
                    reason='missing_speaker' if a.score is None else 'weak_single_speaker' if a.ambiguous or a.score<.70 else 'single_speaker'
                else: reason='single_or_missing_speaker'
                reasons[reason]+=1; candidates.remove(i)
    proposals=[]; regional_count=0; fallback_count=0; deferred_count=0
    pending=set(candidates)
    # Reuse only positive, fully validated splits; a cache miss is not negative evidence.
    if candidates and checkpoint_dir is not None:
        from .shared_alignment_evidence import evidence_key, restore_words
        cached = restore_words(checkpoint_dir, evidence_key(source,language,model,beam,sensitivity), alignment_evidence)
        check()
        if cached is not None:
            proposals = propose_splits(cues,cached,turns,locked,cancel,selected=candidates,punctuation=True,adaptive=adaptive,review_assigned=review_assigned)
            candidates.difference_update(p.row for p in proposals)
            pending=set(candidates)
            if proposals: reasons["shared_words"] += len(proposals)
    # A bounded regional pass is useful only for sparse candidates and a known language.
    # Keep the full-source path for unresolved candidates, dense scopes and auto language.
    windows=[]
    regional_scope=set(candidates)
    # Explicit regional-only review must not silently launch a whole-file ASR.
    # For dense/short sources use a bounded chronological batch instead of
    # rejecting every candidate on the relative-duration heuristic.
    if regional and language!='auto' and not allow_full_fallback:
        regional_scope=set()
        for i in sorted(candidates):
            check()
            if len(regional_scope)>=32: break
            trial=regional_scope | {i}
            planned=plan_word_regions(cues,trial,adaptive=adaptive)
            if sum(b-a for a,b in planned)>120000: break
            regional_scope=trial
        windows=plan_word_regions(cues,regional_scope,adaptive=adaptive)
    else:
        windows=plan_word_regions(cues,candidates,adaptive=adaptive)
    attempted=set()
    asr_used=False
    if regional and language!='auto' and windows and len(windows)<=32 and (not allow_full_fallback or sum(b-a for a,b in windows)<=.25*max(1,cues[-1].end_ms)):
        asr_used=True
        from .region_asr import recognize_word_regions
        words=recognize_word_regions(source,windows,language,model,beam,checkpoint_dir,progress=phase_progress(progress,450,700),cancel=cancel)
        check()
        regional_proposals=propose_splits(cues,words,turns,locked,cancel,selected=regional_scope,punctuation=True,adaptive=adaptive,review_assigned=review_assigned)
        proposals.extend(regional_proposals)
        attempted.update(regional_scope)
        regional_count=len(regional_proposals)
        pending.difference_update(p.row for p in proposals)
        fallback_count=len(pending) if allow_full_fallback else 0
    unattempted=(); unresolved=()
    if pending and not allow_full_fallback:
        unattempted=tuple(sorted(pending-attempted))
        unresolved=tuple(sorted(pending & attempted))
        deferred_count=len(pending)
        reasons['regional_deferred']+=deferred_count
        if language=='auto': reasons['regional_language_required']+=deferred_count
        pending.clear()
    if pending:
        asr_used=True
        words=transcribe_video(source,language,model,beam,sensitivity,return_words=True,progress=phase_progress(progress,700 if regional_count or fallback_count else 450,950),cancel=cancel,checkpoint_dir=checkpoint_dir)
        check()
        proposals.extend(propose_splits(cues,words,turns,locked,cancel,selected=pending,diagnostics=reasons,punctuation=True,adaptive=adaptive,review_assigned=review_assigned))
    if proposals and locked:
        proposals = bind_split_roles(proposals, resolve_locked_roles(cues, turns, locked))
    proposals.sort(key=lambda p:p.row)
    check()
    if progress: progress(1000,1000,'Hoàn tất đề xuất tách câu')
    return SplitReview(tuple(proposals),dict(reasons),len(scope),asr_used,regional_count,fallback_count,deferred_count,unattempted,unresolved)

_REASON_VI={'protected':'Câu được bảo vệ / đã gán vai','duration':'Thời lượng không phù hợp','neighbor':'Chồng timecode câu bên cạnh','boundary':'Từ vượt ranh giới câu','word_coverage':'Thiếu timestamp từ trong câu','word_timing':'Timestamp từ chồng hoặc cách xa','text_mismatch':'Nội dung không khớp','speaker_overlap':'Bằng chứng người nói chồng lấn','weak_speaker':'Bằng chứng người nói yếu','speaker_groups':'Không đủ nhóm người nói phù hợp','short_part':'Đoạn sau tách quá ngắn','single_or_missing_speaker':'Một vai hoặc thiếu bằng chứng','unsorted':'Timecode chưa sắp xếp'}
_REASON_VI.update({'shared_words':'Tách bằng timestamp dùng chung, không nhận dạng lại','regional_language_required':'Chọn ngôn ngữ nguồn cụ thể để kiểm chứng vùng','regional_deferred':'Chưa có đề xuất; chưa chạy lại toàn video','single_speaker':'Một người nói đủ bằng chứng (không cần tách)','missing_speaker':'Không có bằng chứng người nói','weak_single_speaker':'Một vai nhưng bằng chứng yếu','ambiguous_text':'Nhiều vị trí khớp nội dung','boundary_or_text':'Không tìm thấy chuỗi từ khớp trong ranh giới an toàn'})

def plan_word_regions(cues, candidates, *, adaptive=False):
    """Add up to 250ms context without crossing neighboring captions."""
    windows=[]
    for i in sorted(candidates):
        c=cues[i]
        a=max(0,c.start_ms-250,cues[i-1].end_ms if i else 0)
        b=min(c.end_ms+250,cues[i+1].start_ms if i+1<len(cues) else c.end_ms+250)
        if adaptive: a,b=safe_context(cues,i)
        # Keep independent windows disjoint, and never truncate the cue itself.
        if b-a>30000: a,b=c.start_ms,c.end_ms
        if windows and a<windows[-1][1]:
            a=max(a,windows[-1][1]); prev_a,prev_b=windows[-1]
            if a>c.start_ms:
                windows[-1]=(prev_a,c.start_ms); a=c.start_ms
        if a<b: windows.append((a,b))
    return windows

def review_summary(review):
    return '\n'.join([*([f'Chưa tới lượt: {len(review.unattempted_rows)} · Đã kiểm chứng nhưng chưa đủ bằng chứng: {len(review.unresolved_rows)}'] if review.deferred_count else []), f'Đã kiểm tra: {review.checked} · Đề xuất: {len(review.proposals)}', *([f'Kiểm chứng vùng: {review.regional_count} đạt · {review.fallback_count} cần kiểm tra toàn nguồn'] if review.regional_count or review.fallback_count else []), *[f'{n} câu · {_REASON_VI.get(k,k)}' for k,n in sorted(review.reasons.items())]])
