"""Task-local shared discovery facts, independent of inferred role labels."""
from collections import Counter
import re
from .story_structure import row_narrative_evidence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

# Grammatical operators, not names. Reject rather than strip: the remaining
# name may be an object (Bị A...), not a grammatical subject.
_NON_IDENTITY = re.compile(r'^(?:Nếu|Nhưng|Bị|Được|Vì|Dù|Mặc Dù|Giọng|Khi|Tuy)\s+', re.I)

@dataclass(frozen=True)
class DiscoveryFacts:
    counts: Mapping[str, int]
    introductions: frozenset[str]

    @classmethod
    def collect(cls, rows, cancel=None):
        from .story_subject import SUBJECT
        from .story_actor import INTRO
        counts = Counter()
        introductions = set()
        for i, row in enumerate(rows):
            if i % 128 == 0 and cancel is not None and cancel.is_set():
                raise InterruptedError('Đã dừng phân tích truyện')
            if row.kind == 'narration':
                evidence = row_narrative_evidence(row)
                counts.update(m[1] for m in SUBJECT.finditer(evidence)
                              if not _NON_IDENTITY.match(m[1]))
                introductions.update(m[1] for m in INTRO.finditer(evidence)
                                     if not _NON_IDENTITY.match(m[1]))
        return cls(MappingProxyType(dict(counts)), frozenset(introductions))
