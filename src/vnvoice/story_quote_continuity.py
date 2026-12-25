"""Shared, conservative vetoes for same-paragraph speech inheritance.

These are negative cues, not proof of the next speaker's identity. A mention
inside a statement is not a vocative. No new model calls or text edits.
"""
import re
from .story_structure import QUOTES, content_type

_RESERVED = frozenset({'Chưa xác định', 'Người kể chuyện', 'Hệ thống', 'Hiệu ứng âm thanh'})
# Narrow response particles; ordinary declarative continuations are retained.
_RESPONSE = re.compile(r'^(?:vâng|dạ|tuân lệnh|xin lỗi|cảm ơn)\b', re.I)
_QUESTION_END = re.compile(r'[?？][?？!！.…。\s]*$')


def owner_alias_index(aliases, known_names=()):
    """Only unambiguous, nonchained aliases may veto a continuation.

    Registry names take precedence over aliases. The index is built once per
    reconciliation, rather than rescanning the alias table for every turn.
    """
    owners = {}
    for name in known_names:
        if isinstance(name, str) and name.strip():
            owners.setdefault(name.casefold(), set()).add(name)
    groups = {}
    for alias, owner in (aliases or {}).items():
        if not isinstance(alias, str) or not isinstance(owner, str):
            continue
        if not alias.strip() or not owner.strip() or owner in _RESERVED:
            continue
        groups.setdefault(alias.casefold(), set()).add(owner)
    index = {}
    for alias, targets in groups.items():
        if len(targets) != 1 or alias in owners:
            continue
        owner = next(iter(targets))
        key = owner.casefold()
        if key in groups or len(owners.get(key, ())) > 1:
            continue
        index.setdefault(key, []).append(alias)
    return {key: tuple(sorted(values)) for key, values in index.items()}


def speech_body(row):
    text = row.text.strip()
    if text and text[0] in QUOTES and text.endswith(QUOTES[text[0]]):
        return text[1:-1].strip()
    return ''


def is_quote(row):
    return row.kind == 'dialogue' and content_type(row) == 'dialogue' and bool(speech_body(row))


def eligible_anchor(row):
    return is_quote(row) and bool(row.speaker.strip()) and row.speaker not in _RESERVED


def ends_question(row):
    return bool(_QUESTION_END.search(speech_body(row)))


def may_inherit(anchor, target, *, names=()):
    if not eligible_anchor(anchor) or not is_quote(target) or ends_question(anchor):
        return False
    if anchor.text.strip()[0] != target.text.strip()[0]:
        return False
    body = speech_body(target)
    if _RESPONSE.match(body):
        return False
    # Only names explicitly mapped to the same identity are admitted by caller.
    for name in {anchor.speaker, *names}:
        if name and re.match(r'^' + re.escape(name) + r'(?:\s+(?:ơi|à|hả))?\s*[,，!！:：?？]', body, re.I):
            return False
    return True
