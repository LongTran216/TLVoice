"""Shared conservative lexical gate for recognition recovery (RC1031).

Keep display-normalized text distinct from lossy character offsets used by
alignment and edit-distance metrics. Agreement remains evidence, not truth.
"""
import unicodedata
from .precision_content import review_text

POLICY = 'rc1031-lexical-agreement-v1'


def text_key(text):
    return review_text(text) if isinstance(text, str) else ''


def _han(ch):
    return unicodedata.name(ch, '').startswith(('CJK UNIFIED IDEOGRAPH', 'CJK COMPATIBILITY IDEOGRAPH'))


def joined_text(rows):
    """Allow segment splits between Han characters or whole spaced words.

    Never concatenate numeric fragments or Latin word fragments into a new
    token. Internal punctuation remains significant, including at a split.
    """
    parts = []
    previous = ''
    for row in rows:
        text = getattr(row, 'text', None)
        if not isinstance(text, str) or not text_key(text):
            return ''
        text = text.strip()
        if previous and not (_han(previous[-1]) and _han(text[0])):
            parts.append(' ')
        parts.append(text)
        previous = text
    return ''.join(parts)


def rows_key(rows):
    return text_key(joined_text(rows))


def text_agrees(left, right):
    key = text_key(left)
    return bool(key) and key == text_key(right)


def rows_agree(left, right):
    key = rows_key(left)
    return bool(key) and key == rows_key(right)


def row_text_agrees(rows, text):
    key = rows_key(rows)
    return bool(key) and key == text_key(text)
