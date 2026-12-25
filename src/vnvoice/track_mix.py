"""Non-destructive Mixer Pro track controls shared by export and audition."""
def effective_gains(gains, muted=(), solo=()):
    muted, solo = set(muted), set(solo)
    return {name: 0.0 if name in muted or (solo and name not in solo) else value
            for name, value in gains.items()}


def source_status(value, *, optional=False):
    """Cheap filesystem-only validation; actual audio validation belongs to worker."""
    from pathlib import Path
    if not str(value or '').strip():
        return ('Không sử dụng' if optional else 'Chưa chọn nguồn', optional)
    try:
        path = Path(str(value).strip())
        if not path.is_file():
            return 'Không tìm thấy tệp', False
        size = path.stat().st_size
        if size <= 0:
            return 'Tệp rỗng', False
        return f'{size / 1048576:.2f} MiB · Có tệp', True
    except (OSError, ValueError):
        return 'Không thể truy cập tệp', False


def mixer_source_status(paths):
    if len(paths) != 3:
        raise ValueError('Cần ba trường nguồn Mixer.')
    return [source_status(path, optional=i == 2) for i, path in enumerate(paths)]
