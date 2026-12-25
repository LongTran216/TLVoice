"""Exact, project-scoped reuse from the last completed offline narration revision."""
import json
import os
import re
import tempfile
from pathlib import Path
from .narration_content_cache import _digest, digest_file, copy_digest, acceptable_raw_audio, local_model_profile
from .production_runtime import ProjectLock
from .voice_reference_quality import reference_signature, reference_unchanged

POLICY = 'revision-v1'
MAX_CHUNKS = 10000
MAX_INDEX = 8 * 1024 * 1024


def revision_profile(project, retry_transcript, segment_edits):
    # Never infer offline status or reuse across unnamed projects.
    if not project or retry_transcript or os.environ.get('HF_HUB_OFFLINE') != '1':
        return None
    from .narration_content_cache import local_model_profile
    return local_model_profile()


class RevisionReuse:
    def __init__(self, root, identity, folder, cancel=None):
        self.root = Path(root)
        self.folder = Path(folder)
        self.cancel = cancel
        self.index = self.root / ('.revision-' + _digest([POLICY, identity]) + '.json')
        self.previous = None
        self.entries = {}
        try:
            if self.index.stat().st_size > MAX_INDEX:
                return
            data = json.loads(self.index.read_text(encoding='utf-8'))
            name = data['folder']
            if not isinstance(name, str) or not re.fullmatch(r'[0-9a-f]{20}', name) or name == self.folder.name:
                return
            previous = self.root / name
            if previous.is_symlink() or previous.resolve().parent != self.root.resolve():
                return
            rows = data['entries']
            if not isinstance(rows, list) or len(rows) > MAX_CHUNKS:
                return
            for i, row in enumerate(rows, 1):
                text, digest = row
                if not isinstance(text, str) or not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
                    return
                self.entries.setdefault(text, []).append((i, digest))
            self.previous = previous
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            self.entries.clear()

    def fetch(self, text, target):
        if self.previous is None or text not in self.entries:
            return False
        lock = ProjectLock(self.previous / '.synthesis.lock')
        try:
            lock.acquire()
        except (OSError, RuntimeError):
            return False
        target = Path(target)
        temp = target.with_suffix('.revision.wav')
        try:
            for i, digest in self.entries[text]:
                source = self.previous / f'chunk_{i:05d}.wav'
                if source.is_symlink():
                    continue
                try:
                    stamp = reference_signature(source)
                    if (copy_digest(source, temp, self.cancel) == digest
                            and acceptable_raw_audio(temp, cancel=self.cancel)
                            and reference_unchanged(source, stamp)):
                        if self.cancel is not None and self.cancel.is_set():
                            raise InterruptedError("Đã dừng tái sử dụng bản đọc")
                        os.replace(temp, target)
                        return True
                except InterruptedError:
                    raise
                except (OSError, ValueError):
                    continue
            return False
        finally:
            temp.unlink(missing_ok=True)
            lock.release()

    def publish(self, chunks, files):
        if len(chunks) != len(files) or len(chunks) > MAX_CHUNKS:
            return False
        temp = None
        try:
            rows = []
            stamps = []
            for text, path in zip(chunks, files):
                if Path(path).is_symlink():
                    return False
                stamp = reference_signature(path)
                digest = digest_file(path, self.cancel)
                if not reference_unchanged(path, stamp):
                    return False
                rows.append([text, digest])
                stamps.append((path, stamp))
            payload = json.dumps({'folder': self.folder.name, 'entries': rows}, ensure_ascii=False).encode('utf-8')
            if len(payload) > MAX_INDEX:
                return False
            with tempfile.NamedTemporaryFile(dir=self.root, prefix='.revision-', suffix='.tmp', delete=False) as f:
                temp = Path(f.name)
                f.write(payload)
            if self.cancel is not None and self.cancel.is_set():
                raise InterruptedError("Đã dừng lưu chỉ mục bản đọc")
            if not all(reference_unchanged(path, stamp) for path, stamp in stamps):
                return False
            os.replace(temp, self.index)
            return True
        except InterruptedError:
            raise
        except (OSError, ValueError):
            return False
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
