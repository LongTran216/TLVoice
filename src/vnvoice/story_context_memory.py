"""Parse-local, immutable narrative evidence shared by late reasoning providers.
No inferred attribution is cached; offsets and row kinds are unchanged.
"""
from dataclasses import dataclass
from .story_unified import direct_before, direct_after
from .story_memory import SCENE
from .story_scene_memory import _BREAK
from .story_scene_perspective import clauses
from .story_structure import row_narrative_evidence

@dataclass(frozen=True)
class NarrativeFrame:
    parts: tuple[str, ...]
    boundary: bool

class NarrativeContextMemory:
    def __init__(self, rows, index):
        self.rows = rows
        self.index = index
        self._frames = {}
        self._narrative = {}
        self._tags = {}

    def narrative(self, i):
        if i not in self._narrative:
            self._narrative[i] = row_narrative_evidence(self.rows[i])
        return self._narrative[i]

    def frame(self, i):
        if i not in self._frames:
            body = self.narrative(i)
            self._frames[i] = NarrativeFrame(tuple(clauses(body)), bool(SCENE.search(body) or _BREAK.search(body)))
        return self._frames[i]

    def tags(self, i, *, bounded=False):
        rows = self.rows
        before = self.narrative(i-1) if i and rows[i-1].kind == 'narration' else ''
        after = self.narrative(i+1) if i+1 < len(rows) and rows[i+1].kind == 'narration' else ''
        # The same short context is shared by both providers.
        key=(i, bool(bounded and (len(before)>500 or len(after)>500)))
        if key not in self._tags:
            if bounded:before,after=before[-500:],after[:500]
            self._tags[key] = (direct_before(before,self.index), direct_after(after,self.index))
        return self._tags[key]
