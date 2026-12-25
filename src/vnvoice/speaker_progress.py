"""Best-effort, Windows-safe progress reporting for isolated speaker workers.

Progress is advisory: failure to update it must never abort diarization.
"""
import json
import os
from pathlib import Path
import time
import uuid


def write_progress(path, done, total, stage, *, retries=5, delay=0.04):
    if not path:
        return False
    target = Path(path)
    payload = json.dumps({'done': done, 'total': total, 'stage': stage}, ensure_ascii=False)
    temp = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        # A unique temp name avoids concurrent writer collisions.
        temp = target.with_name(f'.{target.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp')
        temp.write_text(payload, encoding='utf-8')
        for attempt in range(retries):
            try:
                os.replace(temp, target)
                return True
            except (PermissionError, OSError):
                if attempt + 1 < retries:
                    time.sleep(delay * (attempt + 1))
        # Best effort only: preserve a valid old progress.json when locked.
        return False
    except (PermissionError, OSError):
        return False
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
