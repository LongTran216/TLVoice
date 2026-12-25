"""Durable voice-copy intent; SQLite is the commit authority."""
from contextlib import contextmanager
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
from . import db
from .production_runtime import ProjectLock
from .media_integrity import source_unchanged, source_signature

@contextmanager
def library_lock():
    lock = ProjectLock(Path(db.DB_PATH).resolve().with_name('voice_library_transaction.lock'))
    lock.acquire()
    try:
        yield
    finally:
        lock.release()


def _schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS voice_copy_intent (id TEXT PRIMARY KEY, state TEXT NOT NULL, payload TEXT NOT NULL)')


def record(intent, *, new=False):
    with db.connect() as conn:
        _schema(conn)
        payload = json.dumps(intent, ensure_ascii=False)
        if new:
            conn.execute('INSERT INTO voice_copy_intent VALUES (?, ?, ?)', (intent['id'], 'pending', payload))
        else:
            cur = conn.execute('UPDATE voice_copy_intent SET payload=? WHERE id=? AND state=?', (payload, intent['id'], 'pending'))
            if cur.rowcount != 1:
                raise RuntimeError('Nhật ký sao chép không còn hợp lệ.')


def commit(conn, intent):
    cur = conn.execute('UPDATE voice_copy_intent SET state=? WHERE id=? AND state=?', ('committed', intent['id'], 'pending'))
    if cur.rowcount != 1:
        raise RuntimeError('Không thể commit nhật ký thư viện.')


def file_hash(path):
    try:
        digest = hashlib.sha256()
        with Path(path).open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                digest.update(block)
        return digest.hexdigest()
    except FileNotFoundError:
        return None


def sync_directory(directory):
    if os.name != 'nt':
        fd = os.open(directory, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def publish_copy(tmp, target, *, flush=True):
    """Same-volume, no-clobber publication; original source is never removed."""
    if os.name == 'nt':
        os.rename(tmp, target)
    else:
        os.link(tmp, target)
        if flush:
            sync_directory(target.parent)


def _repair_missing_committed(entry, tmp, target):
    """Complete an interrupted commit using verified bytes, without overwrites."""
    digest = entry.get('sha256')
    if not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest):
        raise RuntimeError('Bản sao đã commit bị thiếu và chưa có checksum để phục hồi.')
    if target.exists() or target.is_symlink():
        raise RuntimeError('Đích đã bị thay đổi; không ghi đè khi phục hồi.')
    if tmp.is_symlink() or (tmp.exists() and not tmp.is_file()):
        raise RuntimeError('Tệp tạm không hợp lệ; không tự ghi đè.')
    if file_hash(tmp) != digest:
        # A partially written repair is restartable. The private stage was
        # validated by recovery before this call, and source is read-only.
        source = Path(entry['source'])
        if not source.is_absolute() or not source.is_file() or source == target:
            raise RuntimeError('Bản sao đã commit bị thiếu; không còn nguồn xác minh để phục hồi.')
        tmp.parent.mkdir(exist_ok=True)
        tmp.unlink(missing_ok=True)
        checksum = hashlib.sha256()
        stamp = source_signature(source)
        with source.open('rb') as reader, tmp.open('xb') as writer:
            for block in iter(lambda: reader.read(1024*1024), b''):
                writer.write(block); checksum.update(block)
            writer.flush(); os.fsync(writer.fileno())
        if checksum.hexdigest() != digest or not source_unchanged(source, stamp):
            raise RuntimeError('Nguồn không còn khớp checksum cũ; giữ dữ liệu và nhật ký, không ghi đè.')
    publish_copy(tmp, target)
    logging.warning('Đã phục hồi bản sao thư viện bị thiếu sau commit: %s', target)


def settings_intent(values):
    from .preferences import DEFAULTS, SETTINGS_FILE
    return {'before': file_hash(SETTINGS_FILE), 'values': {k: values.get(k, v) for k, v in DEFAULTS.items()}}


def _finish_settings(settings, *, keep_current=False):
    from .preferences import SETTINGS_FILE, DEFAULTS, save_preferences
    desired = settings['values']
    if set(desired) != set(DEFAULTS):
        raise RuntimeError('Nhật ký cài đặt không tương thích; giữ nguyên dữ liệu.')
    try:
        if json.loads(SETTINGS_FILE.read_text(encoding='utf-8')) == desired:
            return
    except (FileNotFoundError, ValueError):
        pass
    if file_hash(SETTINGS_FILE) != settings['before']:
        if keep_current:
            logging.warning('Đã giữ cài đặt hiện tại theo lựa chọn người dùng.')
            return
        raise RuntimeError('Cài đặt đã thay đổi sau khi sao chép; cần đối chiếu thủ công, không ghi đè.')
    save_preferences(desired)


def _path_key(path):
    return os.path.normcase(str(Path(path).expanduser().resolve()))


def _recover_one(conn, ident, state, payload, *, keep_current=False):
    intent = json.loads(payload)
    if not re.fullmatch(r'[a-f0-9]{32}', ident) or intent['id'] != ident or state not in ('pending', 'committed'):
        raise RuntimeError('Nhật ký thư viện không hợp lệ.')
    dest = Path(intent['destination'])
    if not dest.is_absolute() or dest.resolve() != dest:
        raise RuntimeError('Đường dẫn thư viện đã thay đổi; không tự dọn.')
    if not dest.is_dir():
        raise RuntimeError('Thư mục đích không khả dụng; giữ nhật ký cho lần thử sau.')
    stage = dest / ('.vnvoice-migration-' + ident)
    if stage.is_symlink() or (stage.exists() and not stage.is_dir()):
        raise RuntimeError('Thư mục tạm không còn hợp lệ; không tự dọn.')
    refs = {_path_key(r[0]) for r in conn.execute('SELECT reference_path FROM voices')}
    files = intent['files']
    expected = {str(i) + '.partial' for i in range(len(files))}
    if stage.exists() and any(p.name not in expected or p.is_symlink() or not p.is_file() for p in stage.iterdir()):
        raise RuntimeError('Có tệp ngoài nhật ký trong thư mục tạm; giữ lại để kiểm tra.')
    for i, entry in enumerate(files):
        name = entry['name']
        if not name or name in ('.', '..') or '/' in name or '\\' in name or Path(name).name != name:
            raise RuntimeError('Tên tệp trong nhật ký không hợp lệ.')
        target = dest / name
        stamp = entry.get('stamp')
        if stamp is not None and (len(stamp) != 5 or stamp[0] != os.path.normcase(str(target))):
            raise RuntimeError('Dấu nhận dạng tệp không hợp lệ.')
        tmp = stage / (str(i) + '.partial')
        if _path_key(tmp) in refs:
            raise RuntimeError('Tệp tạm đang được tham chiếu; không tự dọn.')
        if state == 'pending' and stamp is not None and target.exists():
            if (_path_key(target) in refs or target.is_symlink() or not stamp[2]
                    or not source_unchanged(target, tuple(stamp))
                    or not entry.get('sha256') or file_hash(target) != entry['sha256']):
                logging.warning('Giữ bản sao không thể xác minh quyền dọn: %s', target)
            else:
                target.unlink()
        if state == 'committed' and _path_key(target) in refs and not target.is_file():
            _repair_missing_committed(entry, tmp, target)
        if tmp.exists():
            tmp.unlink()
    if stage.exists():
        stage.rmdir()
    if state == 'committed' and intent.get('settings') is not None:
        _finish_settings(intent['settings'], keep_current=keep_current)
    conn.execute('DELETE FROM voice_copy_intent WHERE id=?', (ident,))


def recover_locked(*, keep_current=False):
    with db.connect() as conn:
        _schema(conn)
        conn.execute('BEGIN IMMEDIATE')
        records = list(conn.execute('SELECT id,state,payload FROM voice_copy_intent'))
        for ident, state, payload in records:
            _recover_one(conn, ident, state, payload, keep_current=keep_current)
    return len(records)


def recover_voice_transactions():
    """Startup best effort; never interfere with an active migration."""
    try:
        with library_lock():
            return recover_locked()
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        logging.warning('Chưa thể phục hồi giao dịch thư viện: %s', exc)
        return None
