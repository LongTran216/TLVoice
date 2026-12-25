"""Preview-only proxy binding, never an authority for project media/timecode."""
from dataclasses import dataclass
from pathlib import Path
from .media_integrity import source_signature, source_unchanged


@dataclass(frozen=True)
class ProxySession:
    source: str
    proxy: str
    source_stamp: tuple
    proxy_stamp: tuple
    duration_ms: int
    source_width: int
    source_height: int

    @classmethod
    def from_report(cls, report, source, duration_ms):
        source = str(Path(source).resolve(strict=True))
        proxy = str(Path(report['path']).resolve(strict=True))
        if (report.get('timeline_compatible') is not True or source != report['source'] or source == proxy or duration_ms <= 0
                or abs(round(report['duration'] * 1000) - duration_ms) > 50
                or not source_unchanged(source, tuple(report['source_signature']))
                or not source_unchanged(proxy, tuple(report['proxy_signature']))):
            raise ValueError('Proxy hoặc nguồn không còn tương thích với preview hiện tại.')
        return cls(source,proxy,tuple(report['source_signature']),tuple(report['proxy_signature']),int(duration_ms),
                   int(report['source_width']),int(report['source_height']))

    def valid(self, source):
        try:
            return (str(Path(source).resolve()) == self.source and
                    source_unchanged(self.source,self.source_stamp) and
                    source_unchanged(self.proxy,self.proxy_stamp))
        except (OSError,ValueError):
            return False
