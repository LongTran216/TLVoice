"""Copy registered voices to a new library directory, updating SQLite safely."""
from pathlib import Path
import sqlite3
from .db import connect

def migrate_voice_library(destination, *, cancel=None, progress=None, preferences=None):
    """Copy with durable intent; publish and update SQLite without overwriting."""
    import os
    import uuid
    import hashlib
    from .media_integrity import source_signature, source_unchanged
    from . import library_transaction as journal

    def check():
        if cancel is not None and cancel.is_set():
            raise InterruptedError('Đã dừng sao chép thư viện; giữ nguyên hồ sơ cũ.')

    with journal.library_lock():
        journal.recover_locked()
        dest = Path(destination).expanduser().resolve()
        dest.mkdir(parents=True, exist_ok=True)
        sources, updates, targets = {}, [], {}
        with connect() as db:
            rows = [tuple(row) for row in db.execute('SELECT id,reference_path FROM voices ORDER BY id')]
        for voice_id, old in rows:
            check()
            source = Path(old).expanduser().resolve(strict=True)
            if not source.is_file():
                raise FileNotFoundError(f'Không tìm thấy giọng gốc: {source}')
            target = dest/source.name
            if source == target:
                continue
            key = target.name.casefold()
            if key in targets and targets[key] != source:
                raise FileExistsError(f'Hai mẫu giọng trùng tên: {target.name}')
            if target.exists() or target.is_symlink():
                raise FileExistsError(f'Đã có file cùng tên, không ghi đè: {target}')
            targets[key] = source
            sources[source] = source_signature(source)
            updates.append((str(target), voice_id, old))
        ident = uuid.uuid4().hex
        stage = dest/('.vnvoice-migration-'+ident)
        if stage.exists() or stage.is_symlink():
            raise FileExistsError(str(stage))
        intent = dict(id=ident, destination=str(dest), files=[dict(name=p.name, source=str(p)) for p in sources],
                      settings=journal.settings_intent(preferences) if preferences is not None else None)
        journal.record(intent, new=True)
        try:
            stage.mkdir()
            total = sum(stamp[3] for stamp in sources.values())
            done = 0
            for i, (source, stamp) in enumerate(sources.items()):
                check()
                tmp = stage/(str(i)+'.partial')
                checksum = hashlib.sha256()
                with tmp.open('xb') as writer, source.open('rb') as reader:
                    while True:
                        check()
                        block = reader.read(1024*1024)
                        if not block:
                            break
                        writer.write(block); checksum.update(block)
                        done += len(block)
                        if progress:
                            progress(min(99, int(100*done/max(1,total))), 100, 'Đang sao chép thư viện giọng')
                    writer.flush(); os.fsync(writer.fileno())
                if tmp.stat().st_size != stamp[3] or not source_unchanged(source, stamp):
                    raise IOError('Mẫu giọng nguồn đã thay đổi trong khi sao chép.')
                tmp_stamp = source_signature(tmp)
                intent['files'][i]['stamp'] = (os.path.normcase(str(dest/source.name)), *tmp_stamp[1:])
                intent['files'][i]['sha256'] = checksum.hexdigest()
            journal.record(intent)
            check()
            with connect() as db:
                db.execute('BEGIN IMMEDIATE')
                current = [tuple(row) for row in db.execute('SELECT id,reference_path FROM voices ORDER BY id')]
                if current != rows:
                    raise RuntimeError('Danh sách giọng đã thay đổi; hãy quét lại rồi thử.')
                for i, (source, stamp) in enumerate(sources.items()):
                    check()
                    if not source_unchanged(source, stamp):
                        raise RuntimeError('Mẫu giọng nguồn đã thay đổi; hãy thử lại.')
                    tmp = stage/(str(i)+'.partial'); target = dest/source.name
                    journal.publish_copy(tmp, target, flush=False)
                if sources:
                    journal.sync_directory(dest)
                check()
                for path, voice_id, old in updates:
                    cursor = db.execute('UPDATE voices SET reference_path=? WHERE id=? AND reference_path=?', (path, voice_id, old))
                    if cursor.rowcount != 1:
                        raise RuntimeError('Hồ sơ giọng đã thay đổi trước khi lưu.')
                journal.commit(db, intent)
        except BaseException:
            journal.recover_locked()
            raise
        journal.recover_locked()
        return len(updates)


def scan_voice_library(directory):
    """List local audio files without modifying registered voices."""
    directory=Path(directory).expanduser().resolve()
    if not directory.is_dir():return []
    return sorted((p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in ('.wav','.mp3','.flac','.ogg')),
                  key=lambda p:(p.name.casefold(), p.name))


def _sync_plan(directory, files, rows, auto_register=True, remove_missing=False):
    from collections import defaultdict
    by_name = defaultdict(list)
    for file in files:
        by_name[file.name.casefold()].append(file)
    names = {r['name'].casefold() for r in rows}
    paths = {str(Path(r['reference_path']).expanduser().resolve()).casefold() for r in rows}
    changes = dict(add=[], repair=[], remove=[], missing=[], unavailable=[], ambiguous=[], scanned=len(files))
    repairs, removals, additions = [], [], []
    missing_names = defaultdict(int)
    statuses = {}
    by_path = {}
    for row in rows:
        path = row['reference_path']
        if path not in by_path:
            by_path[path] = voice_reference_status(path)
        status = statuses[row['id']] = by_path[path]
        if status == 'missing':
            missing_names[Path(row['reference_path']).name.casefold()] += 1
    for row in rows:
        old = Path(row['reference_path']).expanduser()
        status = statuses[row['id']]
        if status == 'ready':
            continue
        if status == 'unavailable':
            changes['unavailable'].append(row['name']); continue
        candidates = by_name.get(old.name.casefold(), [])
        if len(candidates) > 1 or (candidates and missing_names[old.name.casefold()] > 1):
            changes['ambiguous'].append(row['name']); continue
        if candidates:
            candidate = candidates[0]
            if str(candidate.resolve()).casefold() in paths or voice_reference_status(candidate) != 'ready':
                changes['ambiguous'].append(row['name']); continue
            repairs.append((str(candidate), row)); changes['repair'].append(row['name'])
            paths.add(str(candidate.resolve()).casefold())
        elif remove_missing and old.resolve().parent == directory:
            removals.append(row); changes['remove'].append(row['name'])
        else:
            changes['missing'].append(row['name'])
    blocked = {f.name.casefold() for f in files if missing_names[f.name.casefold()] > 1}
    if auto_register:
        for file in files:
            if file.name.casefold() in blocked:
                continue
            if str(file.resolve()).casefold() in paths or file.stem.casefold() in names:
                continue
            if len(by_name[file.name.casefold()]) != 1:
                continue
            additions.append(file); changes['add'].append(file.stem)
            names.add(file.stem.casefold())
    return changes, repairs, removals, additions


def _directory_snapshot(directory):
    directory = Path(directory).expanduser().resolve()
    if not directory.is_dir():
        raise FileNotFoundError(f'Thư mục thư viện không tồn tại: {directory}')
    return directory, scan_voice_library(directory)


def reconcile_voice_library(directory, *, auto_register=True, remove_missing=False, snapshot=None):
    from datetime import datetime
    directory, files = snapshot if snapshot is not None else _directory_snapshot(directory)
    if not directory.is_dir():
        raise FileNotFoundError(f'Thư mục thư viện không tồn tại: {directory}')
    with connect() as db:
        db.row_factory = sqlite3.Row
        db.execute('BEGIN IMMEDIATE')
        rows = list(db.execute('SELECT id,name,reference_path FROM voices ORDER BY id'))
        changes, repairs, removals, additions = _sync_plan(directory, files, rows, auto_register, remove_missing)
        updated = added = removed = 0
        for path, row in repairs:
            if voice_reference_status(row['reference_path']) == 'missing' and voice_reference_status(path) == 'ready':
                db.execute('UPDATE voices SET reference_path=? WHERE id=?', (path,row['id'])); updated += 1
        for row in removals:
            if directory.is_dir() and voice_reference_status(row['reference_path']) == 'missing':
                db.execute('DELETE FROM voices WHERE id=?', (row['id'],))
                db.execute('DELETE FROM voice_settings WHERE name=?', (row['name'],)); removed += 1
        for file in additions:
            if voice_reference_status(file) == 'ready':
                db.execute('INSERT INTO voices(name,reference_path,notes,created_at) VALUES(?,?,?,?)',
                           (file.stem,str(file),'Tự phát hiện trong thư viện',datetime.now().isoformat(timespec='seconds'))); added += 1
    return dict(updated=updated, added=added, removed=removed, missing=changes['missing'],
                unavailable=changes['unavailable'], ambiguous=changes['ambiguous'], scanned=len(files))


def plan_voice_library_sync(directory, *, remove_missing=False):
    directory, files = _directory_snapshot(directory)
    with connect() as db:
        db.row_factory = sqlite3.Row
        rows = list(db.execute('SELECT id,name,reference_path FROM voices ORDER BY id'))
    changes, _, removals, _ = _sync_plan(directory, files, rows, remove_missing=remove_missing)
    changes['remove_records'] = [dict(row) for row in removals]
    return changes


def voice_reference_status(path):
    """Distinguish a missing file from an unreadable or disconnected source."""
    import stat
    if not path or not str(path).strip():
        return 'missing'
    source = Path(path).expanduser()
    try:
        return 'ready' if stat.S_ISREG(source.stat().st_mode) else 'missing'
    except (FileNotFoundError, NotADirectoryError):
        try:
            # A missing drive/root is not evidence that a file was deleted.
            if source.anchor and not Path(source.anchor).is_dir():
                return 'unavailable'
        except OSError:
            return 'unavailable'
        return 'missing'
    except (OSError, ValueError):
        return 'unavailable'


def remove_missing_voice_records(records):
    """Remove only explicitly approved, unchanged, still-missing registrations.

    Never deletes audio files. Recheck identity under a database write lock.
    """
    removed = []
    with connect() as db:
        db.execute('BEGIN IMMEDIATE')
        for record in records:
            row = db.execute('SELECT id,name,reference_path FROM voices WHERE id=?', (record['id'],)).fetchone()
            if row is None or any(row[k] != record[k] for k in ('name', 'reference_path')):
                continue
            if voice_reference_status(row['reference_path']) != 'missing':
                continue
            db.execute('DELETE FROM voices WHERE id=?', (row['id'],))
            db.execute('DELETE FROM voice_settings WHERE name=?', (row['name'],))
            removed.append(row['name'])
    return removed
