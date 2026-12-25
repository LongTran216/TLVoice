import json
from pathlib import Path
from unittest.mock import patch
import subprocess
import pytest
from vnvoice.smart_media_inspector import inspect_media


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        inspect_media(tmp_path / 'missing.mp4', ffprobe='ffprobe')


def test_silent_video_reports_no_asr(tmp_path):
    media = tmp_path / 'silent.mp4'
    media.write_bytes(b'placeholder')
    data = {'format': {'duration': '5.2'}, 'streams': [{'codec_type': 'video', 'codec_name': 'h264', 'width': 640, 'height': 360}]}
    with patch('vnvoice.smart_media_inspector.subprocess.run', return_value=subprocess.CompletedProcess([], 0, json.dumps(data), '')):
        result = inspect_media(media, ffprobe='ffprobe')
    assert result['duration_seconds'] == 5.2
    assert result['audio_streams'] == []
    assert result['hard_subtitles'] == 'unknown'
    assert 'silent_video' in [x['workflow'] for x in result['suggestions']]
    assert 'transcription' not in [x['workflow'] for x in result['suggestions']]


def test_audio_and_subtitle_streams(tmp_path):
    media = tmp_path / 'movie.mkv'
    media.write_bytes(b'x')
    data = {'streams': [{'codec_type': 'audio', 'codec_name': 'aac'}, {'codec_type': 'subtitle', 'codec_name': 'subrip', 'tags': {'language': 'vie'}}]}
    with patch('vnvoice.smart_media_inspector.subprocess.run', return_value=subprocess.CompletedProcess([], 0, json.dumps(data), '')):
        result = inspect_media(media, ffprobe='ffprobe')
    assert result['subtitle_streams'][0]['language'] == 'vie'
    assert 'transcription' in [x['workflow'] for x in result['suggestions']]


def test_probe_failure(tmp_path):
    media = tmp_path / 'broken.mp4'
    media.write_bytes(b'x')
    with patch('vnvoice.smart_media_inspector.subprocess.run', return_value=subprocess.CompletedProcess([], 1, '', 'invalid media')):
        with pytest.raises(RuntimeError, match='invalid media'):
            inspect_media(media, ffprobe='ffprobe')
