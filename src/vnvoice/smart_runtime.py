"""Smart hardware auto-profiling, preflight audit, and per-chapter resume ledger."""
from __future__ import annotations
import logging
_logger = logging.getLogger(__name__)

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

from .slideshow_engine import (
    DURATION_TOLERANCE_SECONDS,
    ffmpeg_has_filter,
    is_image_source,
    is_slideshow_manifest,
    load_slideshow_manifest,
    probe_image_dimensions,
    suggest_smart_fit,
)


def _memory_info_gb() -> tuple[float, float]:
    """Return (total_ram_gb, available_ram_gb) with psutil or stdlib fallback."""
    try:
        import psutil
        vm = psutil.virtual_memory()
        return round(vm.total / (1024 ** 3), 2), round(vm.available / (1024 ** 3), 2)
    except Exception:
        pass
    meminfo = Path('/proc/meminfo')
    if meminfo.is_file():
        try:
            vals = {}
            for line in meminfo.read_text(encoding='utf-8').splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0].endswith(':'):
                    vals[parts[0][:-1]] = int(parts[1])  # kB
            total = vals.get('MemTotal', 0) / (1024 ** 2)
            avail = vals.get('MemAvailable', vals.get('MemFree', 0)) / (1024 ** 2)
            return round(total, 2), round(avail, 2)
        except (OSError, ValueError):
            pass
    return 0.0, 0.0


def _detect_gpu_encoder() -> str | None:
    ffmpeg_bin = shutil.which('ffmpeg')
    if not ffmpeg_bin:
        return None
    try:
        proc = subprocess.run(
            [ffmpeg_bin, '-hide_banner', '-encoders'],
            capture_output=True, text=True, timeout=8,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if proc.returncode != 0:
            return None
        for candidate in ('h264_nvenc', 'h264_qsv', 'h264_amf'):
            if candidate in proc.stdout:
                return candidate
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def detect_hardware_profile() -> dict:
    """Inspect local CPU, RAM, FFmpeg capabilities and suggest a tuned VNVoice preset."""
    logical_cpus = os.cpu_count() or 2
    total_ram_gb, avail_ram_gb = _memory_info_gb()
    ffmpeg_ok = bool(shutil.which('ffmpeg'))
    xfade_ok = ffmpeg_has_filter('xfade') if ffmpeg_ok else False
    zoompan_ok = ffmpeg_has_filter('zoompan') if ffmpeg_ok else False
    hw_encoder = _detect_gpu_encoder() if ffmpeg_ok else None

    if (total_ram_gb and total_ram_gb <= 9.0) or logical_cpus <= 4:
        profile_key = 'low_ram'
        label = 'Tiết kiệm RAM (tối ưu máy 8GB / laptop)'
        recommended = {
            'profile': 'balanced',
            'width': 1280,
            'height': 720,
            'fps': 24,
            'codec': 'h264',
            'crf': 25,
            'preset': 'fast',
            'audio_kbps': 96,
            'mono': True,
            'slideshow_transition': 'auto' if xfade_ok else 'fade_black',
            'ken_burns': 'off',
            'threads': min(2, logical_cpus),
        }
    elif total_ram_gb >= 15.0 and logical_cpus >= 8:
        profile_key = 'quality'
        label = 'Chất lượng cao (máy RAM ≥ 16GB)'
        recommended = {
            'profile': 'quality',
            'width': 1920,
            'height': 1080,
            'fps': 30,
            'codec': 'h264',
            'crf': 22,
            'preset': 'medium',
            'audio_kbps': 128,
            'mono': False,
            'slideshow_transition': 'auto' if xfade_ok else 'fade_black',
            'ken_burns': 'subtle' if zoompan_ok else 'off',
            'threads': min(6, logical_cpus),
        }
    else:
        profile_key = 'balanced'
        label = 'Cân bằng (máy tầm trung)'
        recommended = {
            'profile': 'balanced',
            'width': 1280,
            'height': 720,
            'fps': 24,
            'codec': 'h264',
            'crf': 24,
            'preset': 'medium',
            'audio_kbps': 96,
            'mono': True,
            'slideshow_transition': 'auto' if xfade_ok else 'fade_black',
            'ken_burns': 'subtle' if zoompan_ok else 'off',
            'threads': min(4, logical_cpus),
        }

    return {
        'profile_key': profile_key,
        'label': label,
        'platform': platform.platform(),
        'cpu_count': logical_cpus,
        'total_ram_gb': total_ram_gb,
        'available_ram_gb': avail_ram_gb,
        'ffmpeg_available': ffmpeg_ok,
        'xfade_supported': xfade_ok,
        'zoompan_supported': zoompan_ok,
        'hardware_encoder': hw_encoder,
        'recommended': recommended,
    }


@dataclass
class PreflightReport:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    estimated_mb: float = 0.0
    total_audio_seconds: float = 0.0
    visual_count: int = 0
    audio_count: int = 0

    def summary_text(self) -> str:
        lines = [
            f"Trạng thái: {'SẴN SÀNG XUẤT' if self.ok else 'CẦN SỬA LỖI TRƯỚC KHI XUẤT'}",
            f"Nguồn: {self.visual_count} hình · {self.audio_count} audio ({self.total_audio_seconds:.1f}s)",
            f"Ước tính dung lượng MP4 tham khảo: ~{self.estimated_mb:.1f} MB",
        ]
        if self.errors:
            lines.append('\nLỗi chặn:')
            lines.extend(f'  • {e}' for e in self.errors)
        if self.warnings:
            lines.append('\nCảnh báo:')
            lines.extend(f'  • {w}' for w in self.warnings)
        if self.recommendations:
            lines.append('\nĐề xuất thông minh:')
            lines.extend(f'  • {r}' for r in self.recommendations)
        return '\n'.join(lines)


def run_preflight_audit(
    visual_paths: list[str | Path],
    audio_paths: list[str | Path],
    *,
    target_width: int = 1280,
    target_height: int = 720,
    audio_kbps: int = 96,
    fit: str = 'contain',
    total_audio_seconds: float | None = None,
    output_dir: str | Path | None = None,
    auto_fit_audio: bool = True,
) -> PreflightReport:
    """Run a fast single-page preflight audit before committing to a long video export."""
    errors: list[str] = []
    warnings: list[str] = []
    recs: list[str] = []

    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        errors.append('Chưa tìm thấy FFmpeg hoặc FFprobe trong PATH.')
    if not visual_paths:
        errors.append('Chưa chọn nguồn hình (video, ảnh tĩnh hoặc slideshow JSON).')
    if not audio_paths:
        errors.append('Chưa chọn audio lời đọc.')

    seen_visuals: set[str] = set()
    for raw in visual_paths:
        p = Path(raw)
        if not p.is_file():
            errors.append(f'Thiếu file hình: {p.name}')
            continue
        key = str(p.resolve())
        if key in seen_visuals:
            warnings.append(f'Nguồn hình bị chọn trùng: {p.name}')
        seen_visuals.add(key)

        if is_slideshow_manifest(p):
            try:
                entries, trans_s, _st = load_slideshow_manifest(
                    p, total_audio_seconds if len(visual_paths) == 1 else None,
                    require_match=(len(visual_paths) == 1 and total_audio_seconds is not None and not auto_fit_audio),
                )
                slide_sum = sum(d for _, d in entries)
                if total_audio_seconds and len(visual_paths) == 1 and abs(slide_sum - total_audio_seconds) > DURATION_TOLERANCE_SECONDS:
                    if auto_fit_audio:
                        recs.append(f'{p.name}: lệch {slide_sum - total_audio_seconds:+.2f}s — sẽ TỰ CĂN khớp {total_audio_seconds:.1f}s audio khi xuất.')
                    else:
                        warnings.append(f'{p.name}: lệch thời lượng {slide_sum - total_audio_seconds:+.2f}s so với audio.')
                mismatch = 0
                for img, _d in entries[:12]:
                    dims = probe_image_dimensions(img)
                    if dims:
                        _rf, div = suggest_smart_fit(dims[0], dims[1], target_width, target_height, current_fit=fit)
                        if div:
                            mismatch += 1
                if mismatch and fit != 'blur':
                    recs.append(f'{p.name}: {mismatch} ảnh lệch tỷ lệ so với {target_width}×{target_height} — nên bật Nền mờ thông minh (blur).')
                if trans_s > 0:
                    recs.append(f'{p.name}: dùng chuyển cảnh {trans_s:.2f}s (tự ưu tiên xfade, fallback fade đen).')
            except (ValueError, FileNotFoundError) as exc:
                errors.append(f'Manifest {p.name}: {exc}')
        else:
            dims = probe_image_dimensions(p)
            if dims:
                _rf, div = suggest_smart_fit(dims[0], dims[1], target_width, target_height, current_fit=fit)
                if div and fit != 'blur':
                    recs.append(f'{p.name} ({dims[0]}×{dims[1]}) lệch tỷ lệ so với {target_width}×{target_height} — nên chọn Nền mờ (blur).')
            elif is_image_source(p):
                warnings.append(f'Không đọc được kích thước ảnh: {p.name}')

    for raw in audio_paths:
        p = Path(raw)
        if not p.is_file():
            errors.append(f'Thiếu file audio: {p.name}')
        elif p.stat().st_size == 0:
            errors.append(f'File audio rỗng (0 byte): {p.name}')

    dur = float(total_audio_seconds or 0.0)
    # Conservative estimate for speech + 720p/1080p video (~650-1400 kbps video for slides/story).
    video_kbps = 900 if target_width >= 1920 else 550
    est_mb = round(dur * (video_kbps + audio_kbps) / 8000, 1) if dur > 0 else 0.0

    if output_dir:
        try:
            usage = shutil.disk_usage(Path(output_dir))
            free_mb = usage.free / (1024 ** 2)
            if free_mb < max(200.0, est_mb * 3):
                warnings.append(f'Dung lượng ổ đĩa còn thấp ({free_mb:.0f} MB trống); cần tối thiểu ~{max(200.0, est_mb * 3):.0f} MB.')
        except OSError:
            pass

    if len(audio_paths) >= 2:
        recs.append('Phát hiện nhiều chương audio: có thể bật "Xuất kèm gói YouTube" để tự tạo chapters.txt + thumbnail.')

    return PreflightReport(
        ok=not errors,
        errors=errors,
        warnings=warnings,
        recommendations=recs,
        estimated_mb=est_mb,
        total_audio_seconds=dur,
        visual_count=len(visual_paths),
        audio_count=len(audio_paths),
    )


class ResumeLedger:
    """Atomic JSON checkpoint so multi-chapter overnight jobs can resume safely."""

    def __init__(self, ledger_path: str | Path, job_id: str = ''):
        self.path = Path(ledger_path)
        self.job_id = job_id
        self.completed: dict[str, dict] = {}
        self.failed: dict[str, str] = {}
        if self.path.is_file():
            self.load()

    def load(self) -> None:
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if not self.job_id or data.get('job_id') == self.job_id:
                self.completed = dict(data.get('completed') or {})
                self.failed = dict(data.get('failed') or {})
        except (OSError, json.JSONDecodeError, TypeError):
            self.completed = {}
            self.failed = {}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            'schema': 1,
            'job_id': self.job_id,
            'updated_at': datetime.now(timezone.utc).isoformat(),
            'completed': self.completed,
            'failed': self.failed,
        }
        tmp = self.path.with_suffix(self.path.suffix + '.tmp')
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(self.path)

    def is_done(self, key: str, expected_path: str | Path | None = None) -> bool:
        entry = self.completed.get(key)
        if not entry:
            return False
        if expected_path is not None:
            p = Path(expected_path)
            return p.is_file() and p.stat().st_size > 0
        return True

    def mark_done(self, key: str, output_path: str | Path = '', meta: dict | None = None) -> None:
        self.failed.pop(key, None)
        self.completed[key] = {'output': str(output_path), **(meta or {})}
        self.save()

    def mark_failed(self, key: str, error: str) -> None:
        self.failed[key] = str(error)[:500]
        self.save()

    def pending(self, keys: list[str]) -> list[str]:
        return [k for k in keys if not self.is_done(k)]
