"""Read-only, bounded identity hints from a single saved story project.
No inferred speaker, future chapter, or historical presence is evidence.
"""
from dataclasses import dataclass
from pathlib import Path
from contextlib import closing
import re
from collections import Counter
import sqlite3
from .story_memory import SPECIAL
from .character_director import plausible_name
from .story_structure import narrative_evidence


def chapter_number(value):
    m = re.fullmatch(r'(?:(?:chuong|chương|chapter)[ _-]*)?(\d{1,9})', value.strip(), re.I)
    return int(m[1]) if m else None


def valid_name(value):
    from .story_dynamic_identity import is_provisional
    return not is_provisional(value) and isinstance(value, str) and value == value.strip() and value.casefold() not in {n.casefold() for n in SPECIAL} and plausible_name(value) and not any(c in value for c in '\r\n\t')


@dataclass(frozen=True)
class ProjectMemory:
    names: tuple = ()
    aliases: tuple = ()

    def hints(self, context):
        # Match only narrative text, never dialogue-only mentions. No historical
        # passage or guessed relation is injected into the prompt.
        narrative = '\n'.join(narrative_evidence(r) for r in context if r['kind']=='narration')
        def present(name):
            return bool(re.search(r'(?<!\w)'+re.escape(name)+r'(?!\w)', narrative, re.I))
        aliases = [(a,n) for a,n in self.aliases if present(a)][:12]
        names = [n for n in self.names if present(n)][:24]
        return {'known_names': names, 'aliases': [{'alias':a,'canonical':n} for a,n in aliases]}


def load_memory(project, chapter, cancel=None):
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đọc bộ nhớ')
    path = Path(project).expanduser().resolve()
    if not path.is_file(): return ProjectMemory()
    current = chapter_number(chapter)
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=3)) as db:
        db.execute('BEGIN')
        names = {n for n, in db.execute('SELECT name FROM characters ORDER BY name LIMIT 4096') if valid_name(n)}
        # Unknown chapter numbering: use only explicit project registry/aliases.
        if current is not None:
            prior = []
            for i, (cid,) in enumerate(db.execute('SELECT id FROM chapters')):
                if i % 128 == 0 and cancel is not None and cancel.is_set():
                    raise InterruptedError('Đã dừng đọc bộ nhớ')
                num = chapter_number(cid)
                if num is not None and num < current: prior.append((num,cid))
            for _,cid in sorted(prior, reverse=True)[:32]:
                if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đọc bộ nhớ')
                names.update(n for n, in db.execute("SELECT DISTINCT speaker FROM segments WHERE chapter_id=? AND kind='dialogue' AND review='confirmed' ORDER BY speaker LIMIT 1024",(cid,)) if valid_name(n))
        raw = [(a,n) for a,n in db.execute('SELECT alias,canonical FROM aliases ORDER BY alias LIMIT 4096') if valid_name(a) and valid_name(n)]
    # Reject case collisions, chained aliases, and aliases shadowing a known name.
    counts = Counter(a.casefold() for a,n in raw)
    canonical = {n.casefold() for n in names}
    keys = {a.casefold() for a,n in raw}
    # Case-insensitive lookup must not silently choose one of two stored
    # spellings. Keep ambiguous names reserved so aliases cannot shadow them.
    name_counts = Counter(n.casefold() for n in names)
    retained = tuple(sorted(n for n in names if name_counts[n.casefold()] == 1)[:4096])
    retained_set = set(retained)
    aliases = tuple((a,n) for a,n in raw if counts[a.casefold()]==1 and a.casefold() not in canonical and n.casefold() not in keys and n in retained_set)
    if cancel is not None and cancel.is_set(): raise InterruptedError('Đã dừng đọc bộ nhớ')
    return ProjectMemory(retained, aliases)
