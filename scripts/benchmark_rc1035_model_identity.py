"""Measure real file hashing (synthetic artifacts, no model inference)."""
import json
import tempfile
from pathlib import Path
from time import perf_counter
from vnvoice import local_ai_runtime as rt, decoded_audio_cache as raw


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        model, exe = rt.model_path(root), rt.executable(root)
        dll = exe.parent / 'fixture.dll'
        chunk = bytes(range(256)) * 4096  # 1 MiB
        for path, size in ((model, 128), (exe, 1), (dll, 1)):
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('wb') as f:
                for _ in range(size): f.write(chunk)
        original = raw.digest
        count = [0, 0]
        def measured(path, cancel):
            count[0] += 1; count[1] += path.stat().st_size
            return original(path, cancel)
        raw.digest = measured
        rounds, keys = [], []
        try:
            for label in ('cold', 'warm', 'dll_changed'):
                if label == 'dll_changed':
                    with dll.open('r+b') as f: f.write(b'changed')
                count[:] = [0, 0]
                start = perf_counter()
                keys.append(rt.CheckpointIdentity(root).key)
                rounds.append(dict(stage=label, hash_calls=count[0], hashed_bytes=count[1], seconds=round(perf_counter()-start,6)))
        finally: raw.digest = original
        print(json.dumps(dict(fixture='130 MiB synthetic artifacts; no Qwen inference', rounds=rounds,
                              warm_same_identity=keys[0]==keys[1], changed_identity=keys[1]!=keys[2]), indent=2))

if __name__ == '__main__': main()
