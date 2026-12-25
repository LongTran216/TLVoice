"""RC82: conservative sentence reconstruction with auditable visual evidence."""
from dataclasses import asdict, replace
from difflib import SequenceMatcher
import unicodedata
import math
import re
from bisect import bisect_right


def compact(text):
    return ''.join(c for c in unicodedata.normalize('NFKC', text) if not c.isspace())



def visual_is_strong(row):
    """One confidence gate for reconstruction, review and recovery."""
    count = row.get('count', 0)
    confidence = row.get('confidence', 0)
    return (row.get('review', True) is False and type(count) is int and count >= 2
            and type(confidence) in (int, float) and 0.85 <= confidence <= 1.0
            and math.isfinite(confidence))


def exact_text(text):
    """Preserve word and number boundaries; ignore spacing between Han characters."""
    text = ' '.join(unicodedata.normalize('NFC', text).split())
    return re.sub(r'(?<=[\u3400-\u9fff]) +(?=[\u3400-\u9fff])', '', text)


def join_text(parts):
    result=''
    for part in parts:
        if result and part and not ("\u3400"<=result[-1]<="\u9fff" and "\u3400"<=part[0]<="\u9fff") and not result[-1].isspace() and not part[0].isspace():
            result+=' '
        result+=part
    return result


def fragment(c):
    return c.end_ms-c.start_ms < 700 or len([x for x in c.text if x.isalnum()]) <= 1


def reconstruct_visual(rows, speech, cancel=None):
    """Merge only exact full text evidence, never insert OCR-only speech.

    Input speech must be original language. Preserve acoustic outer boundaries,
    and never merge labeled or positioned differently. Disagreement is review.
    """
    speech = list(speech)
    rows = list(rows)
    if any(c.start_ms < 0 or c.end_ms <= c.start_ms for c in speech) or any(a.end_ms > b.start_ms for a,b in zip(speech,speech[1:])):
        raise ValueError('Timecode ASR không hợp lệ')
    ends = [c.end_ms for c in speech]
    candidates=[]; review=[]
    for j,r in enumerate(rows):
        if cancel is not None and cancel.is_set(): raise InterruptedError('Đã hủy đối chứng OCR')
        a,b=int(r['start_ms']),int(r['end_ms'])
        if a<0 or b<=a: continue
        indices=[]
        for i in range(bisect_right(ends,a),len(speech)):
            c=speech[i]
            if c.start_ms>=b: break
            if min(b,c.end_ms)>max(a,c.start_ms): indices.append(i)
        original=join_text(speech[i].text for i in indices)
        visual=str(r['text'])
        original_exact = exact_text(original)
        same = bool(original_exact) and original_exact == exact_text(visual)
        # Exact agreement needs no quadratic fuzzy comparison when compact forms match.
        left, right = compact(original), compact(visual)
        similarity = 1.0 if left == right else SequenceMatcher(None,left,right,autojunk=False).ratio()
        review.append(dict(visual_index=j,visual_start_ms=a,visual_end_ms=b,visual_text=visual,speech_indices=indices,speech_text=original,exact=same,similarity=similarity,needs_review=not same or not visual_is_strong(r)))
        if not same or not visual_is_strong(r) or not 2<=len(indices)<=8: continue
        group=[speech[i] for i in indices]; first,last=group[0],group[-1]
        if not any(map(fragment,group)) or last.end_ms-first.start_ms>6000: continue
        if any(c.speaker or c.karaoke or (c.x,c.y)!=(first.x,first.y) for c in group): continue
        if any(y.start_ms-x.end_ms>350 or x.text.rstrip().endswith(('。','！','？','!','?','；',';','.')) for x,y in zip(group,group[1:])): continue
        if min(b,last.end_ms)-max(a,first.start_ms)<.75*max(b-a,last.end_ms-first.start_ms): continue
        if any(min(b,c.end_ms)-max(a,c.start_ms)<.75*(c.end_ms-c.start_ms) for c in group): continue
        candidates.append((j,indices,replace(first,end_ms=last.end_ms,text=original)))
    # Reject ambiguity even if another overlapping visual row disagrees.
    from collections import Counter
    uses=Counter(i for r in review for i in r['speech_indices'])
    for row in review:
        if any(uses[i]>1 for i in row['speech_indices']):
            row['needs_review']=True
    accepted={indices[0]:(j,indices,c) for j,indices,c in candidates if all(uses[i]==1 for i in indices)}
    output=[]; changes=[]; original_to_output={}; i=0
    while i<len(speech):
        if i in accepted:
            j,indices,c=accepted[i]; output.append(c); changes.append(dict(visual_index=j,speech_indices=indices,result=asdict(c))); i=indices[-1]+1
        else:
            original_to_output[i]=len(output); output.append(speech[i]); i+=1
    manual=[]
    for row in review:
        indices=row['speech_indices']
        if row['exact'] or len(indices)!=1: continue
        i=indices[0]; r=rows[row['visual_index']]; c=speech[i]
        if uses[i]!=1 or i not in original_to_output or c.speaker or c.karaoke: continue
        if not visual_is_strong(r): continue
        a,b=row['visual_start_ms'],row['visual_end_ms']
        if min(b,c.end_ms)-max(a,c.start_ms)<.75*max(b-a,c.end_ms-c.start_ms): continue
        if row['similarity']<.50 or not compact(row['visual_text']): continue
        manual.append(dict(output_index=original_to_output[i],visual_index=row['visual_index'],original=asdict(c),proposed_text=row['visual_text']))
    return output,dict(manual_candidates=manual,scope='Exact OCR agreement only; differences and visual-only rows require listening. Visual timing is not speech timing.', comparisons=review,merges=changes,unmatched_speech=[i for i in range(len(speech)) if not uses[i]],speech_original=[asdict(c) for c in speech],visual_original=rows,result=[asdict(c) for c in output])


def apply_visual_choices(cues, report, selected):
    """Apply explicitly selected 1:1 corrections without changing timecodes."""
    output=list(cues); applied=[]
    if [asdict(c) for c in output]!=report['result']:
        raise ValueError('Kết quả ASR đã thay đổi')
    candidates=report.get('manual_candidates',[])
    for index in sorted(set(selected)):
        if not isinstance(index,int) or not 0<=index<len(candidates): raise ValueError('Đề xuất không hợp lệ')
        candidate=candidates[index]; i=candidate['output_index']
        if asdict(output[i])!=candidate['original']: raise ValueError('Câu nguồn đã thay đổi')
        output[i]=replace(output[i],text=candidate['proposed_text']); applied.append(candidate)
    return output,dict(report,manual_applied=applied,final_result=[asdict(c) for c in output])
