import tempfile
import unittest
from pathlib import Path
import numpy as np
from vnvoice.speaker_casting import (VoiceProfile, classify_pitch, estimate_pitch,
                                     suggest_voices, save_casting, load_casting)

class SpeakerCastingTests(unittest.TestCase):
    def test_silence_unknown(self):
        self.assertEqual(estimate_pitch(np.zeros(16000, dtype=np.float32)), [])
    def test_low_pitch(self):
        self.assertIn('Thiên nam', classify_pitch([110]*30)[0])
    def test_high_pitch(self):
        self.assertIn('Thiên nữ', classify_pitch([250]*30)[0])
    def test_middle_pitch_unknown(self):
        self.assertEqual(classify_pitch([180]*30)[0], 'Chưa xác định')
    def test_short_sample_unknown(self):
        self.assertEqual(classify_pitch([120]*3)[0], 'Chưa xác định')
    def test_voice_tag(self):
        p = VoiceProfile('SPEAKER_00', 'Thiên nữ (ước lượng)', .7)
        suggest_voices([p], [{'name':'Giọng nữ nhẹ'}, {'name':'Giọng nam trầm'}])
        self.assertEqual(p.voice_suggestion, 'Giọng nữ nhẹ')
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'clip.mp4'; source.touch()
            save_casting(source, folder, [VoiceProfile('S1')], {'S1':'Giọng nữ'}, {'0':'S1'})
            data = load_casting(source, folder)
            self.assertEqual(data['bindings']['S1'], 'Giọng nữ')
            self.assertEqual(data['manual_labels']['0'], 'S1')

if __name__ == '__main__': unittest.main()
