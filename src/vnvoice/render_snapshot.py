"""Isolate subtitles for each queued render; clean up on failure or cancellation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .media_integrity import source_unchanged
from .video_tools import write_ass

def render_with_snapshot(render, video, output, *, cues=(), style=None, expected_sources=(), **kwargs):
    if any(not source_unchanged(path, signature) for path, signature in expected_sources):
        raise RuntimeError('Nguồn đã thay đổi trong lúc chờ xuất. Kiểm tra đầu vào và thêm lại tác vụ.')
    if not cues:
        return render(video, output, subtitle_ass=None, **kwargs)
    with TemporaryDirectory(prefix="vnvoice-render-") as temp:
        ass = write_ass(list(cues), Path(temp) / "snapshot.ass", **(dict(style or {}) | ({"portrait": True} if kwargs.get("output_frame") else {})))
        return render(video, output, subtitle_ass=str(ass), **kwargs)
