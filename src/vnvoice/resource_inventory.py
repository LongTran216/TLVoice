"""Read-only bounded cache inventory. No deletion or network operations."""
import os
import stat
from pathlib import Path


def inventory_roots(roots=None, limit=100000):
    if roots is None:
        home = Path.home()
        local = Path(os.environ.get('LOCALAPPDATA') or home / '.cache')
        hf = Path(os.environ.get('HF_HOME') or home / '.cache/huggingface')
        roots = [('pip', os.environ.get('PIP_CACHE_DIR') or (local / 'pip/Cache' if os.name == 'nt' else local / 'pip')),
                 ('uv', os.environ.get('UV_CACHE_DIR') or (local / 'uv/cache' if os.name == 'nt' else local / 'uv')),
                 ('HF Xet', os.environ.get('HF_XET_CACHE') or hf / 'xet'),
                 ('Torch', os.environ.get('TORCH_HOME') or home / '.cache/torch'),
                 ('ModelScope', os.environ.get('MODELSCOPE_CACHE') or home / '.cache/modelscope'),
                 ('Ollama', os.environ.get('OLLAMA_MODELS') or home / '.ollama/models'),
                 ('LM Studio', home / '.lmstudio/models'),
                 ('LM Studio cache', home / '.cache/lm-studio/models')]
    rows, warnings, seen, paths = [], [], set(), []
    for label, raw in roots:
        p = Path(raw).expanduser().absolute()
        if any(p == old or old in p.parents or p in old.parents for old in paths):
            warnings.append(f'Bỏ qua đường dẫn chồng lặp: {p}'); continue
        paths.append(p)
        count = size = visited = 0
        complete = True
        stack = [p]
        while stack:
            entry = stack.pop()
            visited += 1
            if visited > limit:
                warnings.append(f'Giới hạn quét: {p}'); complete = False; break
            try:
                s = entry.lstat()
                if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 1024:
                    warnings.append(f'Bỏ qua liên kết: {entry}'); complete = False; continue
                if stat.S_ISDIR(s.st_mode):
                    with os.scandir(entry) as it:
                        for child in it:
                            if visited + len(stack) >= limit:
                                complete = False; warnings.append(f'Giới hạn quét: {p}'); break
                            stack.append(Path(child.path))
                elif stat.S_ISREG(s.st_mode):
                    key = (s.st_dev, s.st_ino)
                    if s.st_ino and key in seen: continue
                    if s.st_ino: seen.add(key)
                    count += 1; size += s.st_size
            except FileNotFoundError:
                if entry != p: complete = False; warnings.append(f'Tệp biến mất: {entry}')
            except OSError as exc:
                complete = False; warnings.append(f'Không đọc được {entry}: {exc}')
        rows.append({'name':label,'path':str(p),'bytes':size,'files':count,'complete':complete})
    return {'rows':rows,'warnings':warnings,'policy':'Chỉ đọc; dung lượng logic, có thể thiếu; không xác định dung lượng thu hồi.'}
