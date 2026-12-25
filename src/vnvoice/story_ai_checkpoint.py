"""Local per-project checkpoint. Cache only completed, schema-valid AI replies.
Keys include the whole request, source identity, runtime identity and policy version.
"""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

POLICY = 'scene-ai-checkpoint-v22-source-descriptors'

def checkpoint_path(project, chapter):
    project = Path(project).expanduser().resolve()
    tag = hashlib.sha256(chapter.encode('utf-8')).hexdigest()[:24]
    return project.parent / (project.name + '.ai-checkpoints') / (tag + '.sqlite3')

def key_for(source_hash, identity, endpoint, model, prompt, phase):
    payload = [POLICY, source_hash, identity, endpoint, model, prompt, phase]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()

class Checkpoint:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS replies (key TEXT PRIMARY KEY, result TEXT NOT NULL)')

    def get(self, key):
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            row = db.execute('SELECT result FROM replies WHERE key=?', (key,)).fetchone()
        if row is None:
            return None
        try:
            result = json.loads(row[0])
            return result if valid_reply(result) else None
        except (ValueError, TypeError):
            return None

    def put(self, key, result):
        if not valid_reply(result):
            raise ValueError('Phản hồi AI không đúng cấu trúc')
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute('INSERT OR REPLACE INTO replies VALUES (?,?)', (key, json.dumps(result, ensure_ascii=False)))

def valid_reply(result):
    if not isinstance(result, dict) or not isinstance(result.get('results'), list):
        return False
    for item in result['results']:
        if not isinstance(item, dict) or type(item.get('id')) is not int:
            return False
        if 'speaker' not in item or (item['speaker'] is not None and not isinstance(item['speaker'], str)):
            return False
        if item['speaker'] is None and 'evidence' not in item:
            continue
        evidence = item.get('evidence')
        if not isinstance(evidence, list) or any(not isinstance(e, dict) or type(e.get('id')) is not int or not isinstance(e.get('quote'), str) for e in evidence):
            return False
    return True
