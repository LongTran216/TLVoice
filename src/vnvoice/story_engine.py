"""RC416: per-parse lazy text evidence workspace. No persistent/global cache.
Only text-derived facts are shared; decisions depending on mutable attribution
are recomputed at their original pipeline position.
"""
from functools import cached_property

class NarrativeEvidenceWorkspace:
    def __init__(self, rows, index, cancel=None, *, clause_evidence=None):
        self.rows, self.index, self.cancel = rows, index, cancel
        self.clause_evidence = clause_evidence

    @cached_property
    def turns(self):
        from .story_interaction import graph
        return graph(self.rows, self.index, self.cancel, evidence=self.clause_evidence)

    @cached_property
    def scenes(self):
        from .story_scene_memory import scene_snapshots
        return scene_snapshots(self.rows, self.index, self.cancel, turns=self.turns)

    @cached_property
    def coreference(self):
        from .story_context_coreference import collect
        return collect(self.rows, self.index, self.cancel)

    def invalidate_if_types_changed(self, before):
        """Legacy guard can change method-derived content type."""
        if before != self.types():
            for name in ('turns', 'scenes', 'coreference'):
                self.__dict__.pop(name, None)

    def types(self):
        from .story_structure import content_type
        return tuple(content_type(row) for row in self.rows)


def resolve_context_proposals(rows, index, cancel=None, *, evidence=None, observer=None):
    """Evaluate late contextual providers against one baseline, then commit once.

    Shallow row copies isolate mutable attribution fields; source strings are shared.
    A disagreement is not a majority vote. Only narrowly scoped relational evidence may revise weak automatic labels.
    """
    from copy import copy
    from .story_unified import UNKNOWN, check_cancel
    from .story_interaction import enrich_reaction_replies, enrich_relational_turns, RELATIONAL_REVIEWABLE
    from .story_scene_perspective import enrich_scene_perspective
    from .story_event_bridge import enrich_event_bridges
    from .story_continuity import enrich_continuity
    from .story_context_memory import NarrativeContextMemory
    memory = NarrativeContextMemory(rows, index)
    proposals = {}
    for provider in (enrich_reaction_replies, enrich_relational_turns, enrich_scene_perspective, enrich_event_bridges, enrich_continuity):
        branch = [copy(row) for row in rows]
        if provider is enrich_relational_turns:
            provider(branch, index, cancel, evidence=evidence, revalidate=True)
        elif provider is enrich_reaction_replies:
            provider(branch, index, cancel, evidence=evidence)
        elif provider is enrich_scene_perspective:
            provider(branch, index, cancel, observer=observer, memory=memory)
        elif provider is enrich_continuity:
            provider(branch, index, cancel, memory=memory)
        else:
            provider(branch, index, cancel)
        for i, (base, candidate) in enumerate(zip(rows, branch)):
            check_cancel(cancel, i)
            pending = base.speaker == UNKNOWN and base.method == 'unknown'
            revisable = (provider is enrich_relational_turns and base.review == 'suggested'
                         and base.method in RELATIONAL_REVIEWABLE
                         and candidate.method.startswith('context-relational-')
                         and candidate.speaker != base.speaker)
            if (base.kind == 'dialogue' and (pending or revisable) and base.review != 'confirmed'
                    and candidate.speaker != UNKNOWN and candidate.review == 'suggested'):
                proposals.setdefault(i, []).append((candidate.speaker, candidate.method))
    for i, options in proposals.items():
        check_cancel(cancel, i)
        row = rows[i]
        if len({name for name, _ in options}) != 1:
            row.speaker, row.method, row.review = UNKNOWN, 'conflict', 'pending'
        else:
            row.speaker, row.method = options[0]
            row.review = 'suggested'
    return proposals
