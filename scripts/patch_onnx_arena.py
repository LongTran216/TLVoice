"""Optional helper to permanently set enable_cpu_mem_arena=False in local src/vnvoice/engine.py."""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path


def patch_file(target: Path, dry_run: bool = True) -> bool:
    if not target.is_file():
        print(f'Khong tim thay file: {target}')
        return False
    src = target.read_text(encoding='utf-8')
    if 'enable_cpu_mem_arena' in src:
        updated = re.sub(
            r'enable_cpu_mem_arena\s*=\s*True',
            'enable_cpu_mem_arena = False',
            src,
        )
        if updated == src:
            print('engine.py da co cau hinh enable_cpu_mem_arena=False (khong can sua).')
            return False
    else:
        match = re.search(r'^([ \t]*)(\w+)\s*=\s*(?:ort|onnxruntime)\.SessionOptions\(\)', src, flags=re.M)
        if not match:
            print('Khong tim thay SessionOptions() trong engine.py. Hay dung hook tu dong trong tts_stability.py (da bat san o v8).')
            return False
        indent, var = match.group(1), match.group(2)
        inject = f'\n{indent}{var}.enable_cpu_mem_arena = False\n{indent}{var}.enable_mem_pattern = False'
        updated = src[:match.end()] + inject + src[match.end():]

    if dry_run:
        print(f'[DRY-RUN] Se cap nhat {target} de tat ONNX CPU memory arena.')
        return True
    backup = target.with_suffix(target.suffix + '.bak')
    if not backup.exists():
        shutil.copy2(target, backup)
        print(f'Da sao luu: {backup}')
    target.write_text(updated, encoding='utf-8')
    print(f'Da cap nhat thanh cong: {target}')
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description='Tat ONNX CPU Memory Arena trong engine.py')
    parser.add_argument('path', nargs='?', default='src/vnvoice/engine.py', help='Duong dan den engine.py')
    parser.add_argument('--apply', action='store_true', help='Ghi thay doi that (mac dinh chi xem truoc)')
    args = parser.parse_args()
    patch_file(Path(args.path), dry_run=not args.apply)


if __name__ == '__main__':
    main()
