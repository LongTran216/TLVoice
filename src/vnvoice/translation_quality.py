"""Structural and script checks, not a semantic translation score."""
import re
import unicodedata
from dataclasses import asdict
from collections import Counter
from .cue_alignment import normalized
from .precision_content import review_text



def _word_boundary_required(char):
    return char.isdecimal() or unicodedata.name(char, "").startswith("LATIN")


def _word_char(char):
    # CJK adjacency is normal in mixed Chinese/Latin text.
    name = unicodedata.name(char, "")
    return (char == "_" or unicodedata.category(char).startswith("M")
            or (char.isalnum() and not name.startswith(("CJK ", "HIRAGANA ", "KATAKANA ", "HANGUL "))))


def _bounded(text, start, end, term):
    return not ((start > 0 and _word_boundary_required(term[0]) and _word_char(text[start-1]))
                or (end < len(text) and _word_boundary_required(term[-1]) and _word_char(text[end])))


def matching_terms(text, glossary):
    """Choose non-overlapping longest glossary matches; avoid contradictory nested names."""
    text = unicodedata.normalize('NFC', text)
    occupied = bytearray(len(text))
    matches = []
    for term, preferred in sorted(glossary.items(), key=lambda x: (-len(unicodedata.normalize("NFC", x[0])), x[0])):
        normalized_term = unicodedata.normalize('NFC', term)
        if not normalized_term: continue
        start = 0
        while True:
            pos = text.find(normalized_term, start)
            if pos < 0: break
            end = pos + len(normalized_term)
            bounded = _bounded(text, pos, end, normalized_term)
            if bounded and not any(occupied[pos:end]):
                occupied[pos:end] = b'\x01' * len(normalized_term)
                matches.append((pos, term, preferred))
            start = end if bounded else pos + 1
    return list(dict.fromkeys((term,preferred) for _,term,preferred in sorted(matches)))


def _contains_preferred(folded, preferred):
    term = unicodedata.normalize('NFC', preferred).casefold()
    if not term:
        return True
    # Latin terms must not match inside unrelated words (e.g. An / anh).
    return any(_bounded(folded, m.start(), m.end(), term)
               for m in re.finditer(re.escape(term), folded))


def missing_terms(text, translated, glossary):
    folded = unicodedata.normalize('NFC', translated).casefold()
    return [(a,b) for a,b in matching_terms(text, glossary)
            if not _contains_preferred(folded, b)]


def _digit_tokens(text):
    text = unicodedata.normalize('NFKC', text)
    return [ ''.join(str(unicodedata.decimal(c)) for c in token)
             for token in re.findall(r'\d+', text)]


def _numeric_markers(text):
    """Advisory evidence for explicit signs, percentages and clock separators.

    Compare decimal/group separator adjacency without interpreting numeric value: locale conventions differ.
    Attach markers to their digit run, not merely count punctuation.
    """
    text = unicodedata.normalize('NFKC', text).replace('−', '-')
    markers = []
    for m in re.finditer(r'\d+(?:[.,]\d+)*', text):
        start, end = m.span()
        # Attach signs/rates to the complete explicit number, not only
        # its first/last digit run. Decimal/group convention remains advisory.
        number = tuple(_digit_tokens(m.group()))
        left, right = start - 1, end
        while left >= 0 and text[left].isspace():
            left -= 1
        while right < len(text) and text[right].isspace():
            right += 1
        if left >= 0 and text[left] in '-+':
            before = left - 1
            while before >= 0 and text[before].isspace():
                before -= 1
            # A hyphen between numbers is usually a range, not a sign.
            if before < 0 or not text[before].isdecimal():
                markers.append(('sign', number, text[left]))
        if right < len(text) and text[right] in '%‰':
            markers.append(('rate', number, text[right]))
    for m in re.finditer(r'\d+(?:\s*:\s*\d+)+', text):
        markers.append(('colon', *(_digit_tokens(m.group()))))
    # A decimal/group separator may change between locales, but its
    # disappearance or relocation between digit runs deserves review.
    previous = None
    for m in re.finditer(r'\d+', text):
        if previous is not None and text[previous.end():m.start()] in ('.', ','):
            markers.append(('numeric_separator', *(_digit_tokens(previous.group())), *(_digit_tokens(m.group()))))
        previous = m
    return Counter(markers)


def audit_translation(source, translated, source_lang='', target_lang='', glossary=None, *, duration_aware=False):
    if len(source)!=len(translated):
        raise ValueError('Bản dịch không khớp số dòng phụ đề')
    from .contextual_translation import vietnamese_target, context_blocks, speaker_id
    source_code = source_lang.strip().lower().replace("_", "-").split("-")[0]
    target_code = target_lang.strip().lower().replace("_", "-").split("-")[0]
    issues=[]
    seen = {}
    last_target = {}
    terms = glossary or {}
    blocks = context_blocks(source)
    for i,(a,b) in enumerate(zip(source,translated)):
        left,right=asdict(a),asdict(b)
        left.pop('text'); right.pop('text')
        if left!=right: raise ValueError(f'Bản dịch thay đổi metadata câu {i+1}')
        if not b.text.strip(): raise ValueError(f'Bản dịch trống tại câu {i+1}')
        flags=[]
        if source_code and target_code and source_code!=target_code and review_text(a.text)==review_text(b.text) and any(c.isalpha() for c in a.text):
            flags.append('Nội dung không đổi')
        if vietnamese_target(target_lang) and re.search(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0003134f]',b.text): flags.append('Còn chữ Hán')
        source_nums, target_nums = _digit_tokens(a.text), _digit_tokens(b.text)
        if source_nums and Counter(source_nums) != Counter(target_nums):
            flags.append('Số viết bằng chữ số thay đổi hoặc thiếu')
        elif not source_nums and target_nums:
            flags.append('Bản dịch có chữ số mới; kiểm tra cách diễn đạt số')
        elif source_nums != target_nums:
            flags.append('Thứ tự chữ số thay đổi; kiểm tra ngữ cảnh')
        if source_nums and target_nums and Counter(source_nums) == Counter(target_nums):
            if _numeric_markers(a.text) != _numeric_markers(b.text):
                flags.append('Dấu số, tỷ lệ hoặc dấu phân cách giờ thay đổi; kiểm tra ngữ nghĩa')
        if missing_terms(a.text, b.text, terms):
            flags.append('Thuật ngữ ưu tiên chưa xuất hiện trong bản dịch')
        # Compare exact source and speaker only; contextual variation may be legitimate.
        key = (blocks[i], unicodedata.normalize('NFC', a.text).strip(), speaker_id(a))
        if key[2]:
            if key in seen and review_text(seen[key]) != review_text(b.text):
                flags.append('Cùng câu nguồn và vai nhưng khác bản dịch; kiểm tra ngữ cảnh')
            seen.setdefault(key, b.text)
        # Adjacent, distinct source lines mapped to one long utterance can
        # cause audible repeats. Flag only, as paraphrases can be legitimate.
        if duration_aware:
            spoken = review_text(b.text)
            voice = getattr(b,'speaker','')
            prev=last_target.get((voice,spoken))
            if (len(normalized(spoken))>=8 and prev is not None and
                    0<=b.start_ms-translated[prev].end_ms<=1200 and
                    review_text(source[prev].text)!=review_text(a.text)):
                flags.append(f'Bản dịch trùng câu {prev+1} cùng vai dù nguyên văn khác. Nghe lại trước khi lồng tiếng.')
            last_target[voice,spoken]=i
            from .contextual_translation import duration_warning
            warning = duration_warning(a,b.text,target_lang)
            if warning: flags.append(warning)
        if flags: issues.append({'row':i,'warnings':flags})
    return issues
