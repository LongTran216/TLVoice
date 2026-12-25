"""Local, versioned attribution snapshots for explicit user-controlled export."""
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path
from contextlib import closing
from . import __version__


def ensure_schema(db):
    db.execute('''CREATE TABLE IF NOT EXISTS attribution_history (
        chapter_id TEXT NOT NULL, source_hash TEXT NOT NULL, stage TEXT NOT NULL,
        version TEXT NOT NULL, fingerprint TEXT NOT NULL, payload TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(chapter_id,source_hash,stage,version,fingerprint))''')


def record_snapshot(db, chapter_id, source, rows, stage, *, version=__version__):
    from .story_structure import content_type
    digest=hashlib.sha256(source.encode('utf-8')).hexdigest()
    labels=[dict(start=r.start,end=r.end,kind=r.kind,speaker=r.speaker,method=r.method,
                 review=r.review,subtype=content_type(r)) for r in rows if r.kind=='dialogue']
    payload=json.dumps(labels,ensure_ascii=False,separators=(',',':'))
    fingerprint=hashlib.sha256(payload.encode('utf-8')).hexdigest()
    db.execute('INSERT OR IGNORE INTO attribution_history (chapter_id,source_hash,stage,version,fingerprint,payload) VALUES (?,?,?,?,?,?)',
               (chapter_id,digest,stage,version,fingerprint,payload))


def export_feedback(project, chapter_id, destination, *, cancel=None):
    from .character_director import project_db,load_chapter
    def check():
        if cancel is not None and cancel.is_set():raise InterruptedError('Đã dừng xuất đối chiếu')
    check()
    dest=Path(destination)
    protected={Path(str(project)+suffix).resolve() for suffix in ('','-wal','-shm','-journal')}
    if dest.resolve() in protected:raise ValueError('Không ghi đè cơ sở dữ liệu dự án')
    with closing(project_db(project)) as db:
        db.execute('BEGIN')
        source,rows=load_chapter(db,chapter_id)
        digest=hashlib.sha256(source.encode('utf-8')).hexdigest()
        snapshots=[]
        for stage,version,created,payload in db.execute('SELECT stage,version,created_at,payload FROM attribution_history WHERE chapter_id=? AND source_hash=? ORDER BY rowid',(chapter_id,digest)):
            check();snapshots.append(dict(stage=stage,version=version,created_at=created,rows=json.loads(payload)))
        current=[dict(start=r.start,end=r.end,kind=r.kind,speaker=r.speaker,method=r.method,review=r.review,subtype=r.subtype) for r in rows]
    from .story_reader_author import audit
    from .story_unified import CharacterIndex
    from .story_project_memory import load_memory
    memory=load_memory(project,chapter_id,cancel)
    known={name.casefold():name for name in memory.names}
    known.update({alias.casefold():name for alias,name in memory.aliases})
    index=CharacterIndex(rows,known,cancel,include_anchors=False)
    ledger=audit(rows,index,cancel)
    from .story_identity_graph import IdentityGraph
    from dataclasses import asdict
    from .story_source_ownership import unopposed,expand_source_index
    witnesses=unopposed(rows,index,cancel)
    index,new_names=expand_source_index(index,witnesses)
    graph=IdentityGraph(rows,index,cancel)
    graph_report=dict(schema=1,source_hash=digest,edges=[asdict(e) for e in graph.edges],
                      short_name_hints=graph.hints(0,len(rows),limit=1000),
                      event_hints=graph.event_hints(range(len(rows)),limit=1000),
                      weak_hints_are_not_confirmed=True,
                      source_registry_names=sorted(index.names.values()),
                      source_registry_additions=sorted(new_names.values()),
                      source_registry_witnesses=[dict(target=i,**asdict(w)) for i,w in witnesses.items() if w.actor.casefold() in new_names])
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.feedback-',suffix='.zip',dir=dest.parent);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('source.txt',source)
            z.writestr('identity_graph.json',json.dumps(graph_report,ensure_ascii=False))
            z.writestr('reader_author.json',json.dumps(dict(schema=1,source_hash=digest,rows=ledger),ensure_ascii=False))
            z.writestr('attribution.json',json.dumps(dict(schema=1,chapter_id=chapter_id,source_hash=digest,version=__version__,current=current,snapshots=snapshots),ensure_ascii=False))
        check();os.replace(tmp,dest)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return str(dest)


def confirmed_feedback(source, payload):
    """Read only explicitly confirmed manual dialogue labels for exact source.

    Automatic suggestions are never training labels. Invalid spans or conflicting
    manual labels are rejected rather than silently used as feedback.
    """
    if payload.get('schema') != 1 or payload.get('source_hash') != hashlib.sha256(source.encode('utf-8')).hexdigest():
        raise ValueError('Dữ liệu đối chiếu không khớp nguyên văn')
    labels = {}
    for row in payload.get('current', []):
        if row.get('kind') != 'dialogue' or row.get('review') != 'confirmed' or row.get('method') != 'manual':
            continue
        a,b = row.get('start'),row.get('end')
        name=row.get('speaker')
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(source) or not isinstance(name,str) or not name.strip() or name=='Chưa xác định':
            raise ValueError('Nhãn xác nhận không hợp lệ')
        if (a,b) in labels and labels[a,b]!=name:raise ValueError('Nhãn xác nhận mâu thuẫn')
        labels[a,b]=name
    previous=0
    for a,b in sorted(labels):
        if a<previous:raise ValueError('Nhãn xác nhận chồng lấn')
        previous=b
    return labels
