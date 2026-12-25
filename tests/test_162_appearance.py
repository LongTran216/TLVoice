import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from vnvoice.appearance import panel_overlay
from vnvoice.preferences import load_preferences, save_preferences

class AppearanceTests(unittest.TestCase):
    def test_default(self):
        self.assertEqual(panel_overlay('#111a2d','#0b1324',100),'')
    def test_overlay(self):
        css=panel_overlay('#111a2d','#0b1324',60)
        self.assertIn('rgba(17, 26, 45, 153)',css)
        self.assertNotIn('QVideoWidget',css)
    def test_persistence(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'settings.json'
            save_preferences({'panel_opacity':60,'window_opacity':80},p)
            self.assertEqual(load_preferences(p)['panel_opacity'],60)
            self.assertEqual(load_preferences(p)['window_opacity'],80)
            save_preferences({'panel_opacity':0,'window_opacity':200},p)
            self.assertEqual(load_preferences(p)['panel_opacity'],35)
            self.assertEqual(load_preferences(p)['window_opacity'],100)
