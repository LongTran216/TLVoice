"""Source-bound, bounded historical evidence. Never promote a model guess.
Only earlier facts with exact source offsets may become memory hints.
"""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

POLICY='rc1066i-disk-evidence-1'

class DiskEvidence:
    def __init__(self,path,source,rows,ledger,cancel=None):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.source_hash=hashlib.sha256(source.encode('utf-8')).hexdigest()
        self.count=0
        with closing(sqlite3.connect(self.path,timeout=5)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS evidence (source TEXT, scene INTEGER, rowid_source INTEGER, actor TEXT, role TEXT, start INTEGER, end INTEGER, quote TEXT, PRIMARY KEY(source,scene,rowid_source,actor,role,start,end))')
            db.execute('CREATE INDEX IF NOT EXISTS evidence_lookup ON evidence(source,scene,rowid_source DESC)')
            # Rebuild deterministically from immutable source and current review state.
            db.execute('DELETE FROM evidence WHERE source=?',(self.source_hash,))
            seen=set()
            for i,reading in ledger.items():
                if cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng xây dựng bộ nhớ truyện')
                for fact in reading.evidence:
                    if fact.role not in ('speaker','identity','presence','departed','location-observation','action'):continue
                    if fact.role=='speaker' and reading.conflict:continue
                    key=(reading.scene,fact.actor,fact.role,fact.start,fact.end)
                    if key in seen:continue
                    if not 0<=fact.start<fact.end<=len(source):continue
                    quote=source[fact.start:fact.end]
                    if len(quote)>350 or not quote.strip():continue
                    seen.add(key)
                    db.execute('INSERT OR IGNORE INTO evidence VALUES (?,?,?,?,?,?,?,?)',(self.source_hash,reading.scene,i,fact.actor,fact.role,fact.start,fact.end,quote))
            self.count=db.execute('SELECT COUNT(*) FROM evidence WHERE source=?',(self.source_hash,)).fetchone()[0]

    def hints(self,first,scene,names,*,before_offset,max_items=6,max_chars=850):
        # Previous same-scene evidence only, restricted to named candidates.
        # It may be stale: no claim of current presence or proof of speaker.
        if not names:return []
        names={n.casefold() for n in names}
        with closing(sqlite3.connect(self.path,timeout=5)) as db:
            results=db.execute('SELECT actor,role,start,end,quote,rowid_source FROM evidence WHERE source=? AND scene=? AND rowid_source<? AND end<=? ORDER BY rowid_source DESC,start DESC,actor,role LIMIT 256',(self.source_hash,scene,first,before_offset))
            out=[];seen=set()
            for actor,role,a,b,q,i in results:
                key=(actor,role,a,b)
                if actor.casefold() not in names or key in seen:continue
                item=dict(actor=actor,role=role,start=a,end=b,quote=q,earlier_row=i)
                if len(json.dumps(out+[item],ensure_ascii=False))>max_chars:continue
                out.append(item);seen.add(key)
                if len(out)>=max_items:break
            return out

    def reset_hypotheses(self):
        """Rebuild speculative history through chronological checkpoint replay.
        Never treat old model output as fact, or reuse it across source edits.
        """
        with closing(sqlite3.connect(self.path,timeout=5)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS hypotheses (source TEXT, row_id INTEGER, scene INTEGER, actor TEXT, start INTEGER, end INTEGER, citations TEXT, PRIMARY KEY(source,row_id))')
            db.execute('DELETE FROM hypotheses WHERE source=?',(self.source_hash,))

    def record_agreement(self, rows, i, scene, actor, citations):
        from .story_dynamic_identity import is_provisional
        if is_provisional(actor):return False
        row=rows[i]
        checked=[]; seen=set()
        for j,q in citations:
            if j==i or not 0<=j<len(rows) or not q or rows[j].text.count(q)!=1:continue
            a=rows[j].start+rows[j].text.index(q)
            key=(j,a,a+len(q))
            if key in seen:continue
            seen.add(key)
            checked.append(dict(row=j,start=a,end=a+len(q),quote=q))
        if not checked:return False
        with closing(sqlite3.connect(self.path,timeout=5)) as db, db:
            db.execute('INSERT OR REPLACE INTO hypotheses VALUES (?,?,?,?,?,?,?)',(self.source_hash,i,scene,actor,row.start,row.end,json.dumps(checked,ensure_ascii=False)))
        return True

    def hypothesis_hints(self, first, scene, names, *, before_offset, max_items=4, max_chars=650, allow_recent=False):
        """Only earlier same-scene agreements. Not anchors or proof of identity.
        Exclude evidence from future rows and entries with ambiguous citations.
        """
        names={n.casefold() for n in names}
        if not names and not allow_recent:return []
        with closing(sqlite3.connect(self.path,timeout=5)) as db:
            records=db.execute('SELECT row_id,actor,start,end,citations FROM hypotheses WHERE source=? AND scene=? AND row_id<? AND end<=? ORDER BY row_id DESC LIMIT 128',(self.source_hash,scene,first,before_offset)).fetchall()
        out=[]
        for i,actor,a,b,raw in records:
            if actor.casefold() not in names and not (allow_recent and 0<first-i<=24):continue
            cites=json.loads(raw)
            if any(c['end']>before_offset for c in cites):continue
            item=dict(row=i,actor=actor,start=a,end=b,citations=cites,status='unconfirmed_agreement')
            if len(json.dumps(out+[item],ensure_ascii=False))>max_chars:continue
            out.append(item)
            if len(out)>=max_items:break
        return out
