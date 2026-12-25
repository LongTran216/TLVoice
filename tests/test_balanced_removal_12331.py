"""Tests for bounded sampling and safe validation without AI dependencies."""
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from vnvoice.balanced_subtitle_removal import _cancelled, _probe_fps, _validate_output

class BalancedTests(unittest.TestCase):
    def test_cancel(self):
        event=MagicMock();event.is_set.return_value=True
        with self.assertRaisesRegex(RuntimeError,'hủy'):_cancelled(event)
    def test_fps(self):
        with patch('vnvoice.runtime_diagnostics.require_executable',return_value='ffprobe'),patch('subprocess.run') as run:
            run.return_value.stdout='30000/1001\n'
            self.assertAlmostEqual(_probe_fps('sample.mp4'),29.97003,places=3)
    def test_invalid_fps(self):
        with patch('vnvoice.runtime_diagnostics.require_executable',return_value='ffprobe'),patch('subprocess.run') as run:
            run.return_value.stdout='0/1'
            with self.assertRaises(ValueError):_probe_fps('sample.mp4')
    def test_validation_rejects_no_video(self):
        with patch('vnvoice.runtime_diagnostics.require_executable',return_value='ffprobe'),patch('subprocess.run') as run:
            run.return_value.returncode=0;run.return_value.stdout='audio\n';run.return_value.stderr='' 
            with self.assertRaisesRegex(RuntimeError,'ffprobe'):_validate_output(Path('sample.mp4'))

if __name__=='__main__':unittest.main()
