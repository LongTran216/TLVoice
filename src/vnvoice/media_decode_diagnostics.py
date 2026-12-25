"""Shared bounded FFmpeg log inspection for source audit and ASR."""
TRUNCATION_MARKERS = ('partial file', 'moov atom not found', 'file ended prematurely', 'truncated file', 'input/output error')
AAC_RECOVERY_MARKERS = ('reserved sbr', 'env_facs_q', 'illegal icc', 'ps bits actually read')
OUTPUT_FAILURE_MARKERS = ('no space left on device', 'disk full', 'permission denied', 'error writing trailer', 'error writing output', 'error opening output', 'broken pipe')

def aac_recovery_allowed(diagnostic):
    lower = diagnostic.lower()
    return (not any(m in lower for m in (*TRUNCATION_MARKERS, *OUTPUT_FAILURE_MARKERS))
            and any(m in lower for m in AAC_RECOVERY_MARKERS))

SOURCE_DAMAGE_MESSAGE = ('Nguồn media bị thiếu dữ liệu hoặc không đọc được đầy đủ. '
    'Hãy tải lại video hoàn chỉnh hoặc chọn bản nguồn khác. '
    'Không đổi thông số ASR hay tự phục hồi AAC để bỏ qua lỗi này.')


def inspect_log(log, check=lambda: None):
    """Preserve head/tail and detect important markers anywhere in the log."""
    log.seek(0, 2)
    size = log.tell()
    log.seek(0)
    head = log.read(8192)
    log.seek(max(len(head), size - 8192))
    diagnostic = (head + log.read(8192)).decode('utf-8', 'replace')
    log.seek(0)
    carry = b''
    markers = (*TRUNCATION_MARKERS, *AAC_RECOVERY_MARKERS, *OUTPUT_FAILURE_MARKERS)
    found = set()
    while True:
        check()
        chunk = log.read(65536)
        if not chunk:
            break
        block = carry + chunk.lower()
        found.update(m for m in markers if m.encode() in block)
        carry = block[-128:]
    for marker in sorted(found):
        if marker not in diagnostic.lower():
            diagnostic += '\n' + marker + ' (detected in full log)'
    return diagnostic


def reject_incomplete_source(diagnostic):
    if any(marker in diagnostic.lower() for marker in TRUNCATION_MARKERS):
        raise RuntimeError(SOURCE_DAMAGE_MESSAGE + '\n' + diagnostic[-1600:])
