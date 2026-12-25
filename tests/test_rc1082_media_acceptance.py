"""Real FFmpeg + repository speech fixture; not ASR inference quality."""
import hashlib, tempfile, threading, unittest, wave, subprocess
from pathlib import Path
import numpy as np

from vnvoice.decoded_audio_cache import prepare_audio
from vnvoice.media_integrity import probe_video
from vnvoice.video_tools import parse_srt, render_video
from vnvoice.cue_alignment import propose
from vnvoice.recognition_quality_controller import final_quality
from vnvoice.subtitle_completion import completion_status

FIXTURE=Path(__file__).resolve().parent/'media'/'rc52'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pcm(p):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-ar','16000','-ac','1','-f','s16le','-']),dtype='<i2').astype(float)

class MediaAcceptance(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.source=FIXTURE/'speech.mp4';self.original=sha(self.source)
        self.cues=parse_srt((FIXTURE/'reference.srt').read_text(encoding='utf-8-sig'))

    def test_pcm_decode_repeat_cache_byte_identical(self):
        a,b=self.root/'a.wav',self.root/'b.wav'
        first=prepare_audio(self.source,a,checkpoint_dir=self.root/'cache')
        second=prepare_audio(self.source,b,checkpoint_dir=self.root/'cache')
        self.assertFalse(first.get('recovered'));self.assertTrue(second.get('cache_hit'))
        self.assertEqual(sha(a),sha(b));self.assertEqual(sha(self.source),self.original)
        with wave.open(str(a),'rb') as w:
            self.assertEqual((w.getnchannels(),w.getsampwidth(),w.getframerate()),(1,2,16000))
            self.assertLess(abs(w.getnframes()/16000-12),.08)

    def test_corrupt_cache_redecodes(self):
        a,b=self.root/'a.wav',self.root/'b.wav';cache=self.root/'cache'
        prepare_audio(self.source,a,checkpoint_dir=cache)
        entry=next((cache/'decoded_pcm').glob('*.zip'));entry.write_bytes(b'broken cache')
        result=prepare_audio(self.source,b,checkpoint_dir=cache)
        self.assertFalse(result.get('cache_hit'));self.assertEqual(sha(a),sha(b))

    def test_cancel_keeps_existing_target(self):
        target=self.root/'existing.wav';target.write_bytes(b'unchanged')
        cancel=threading.Event();cancel.set()
        with self.assertRaises(InterruptedError):prepare_audio(self.source,target,checkpoint_dir=self.root/'cache',cancel=cancel)
        self.assertEqual(target.read_bytes(),b'unchanged')
        self.assertEqual(sha(self.source),self.original)

    def test_media_mix_retains_each_reference_utterance(self):
        out=self.root/'mix.mp4'
        render_video(FIXTURE/'silent.mp4',out,narration=FIXTURE/'narration.wav',audio_mode='mix',limit_to_video=True)
        info=probe_video(out)
        self.assertEqual((info['video_streams'],info['audio_streams'],info['subtitle_streams']),(1,1,0))
        self.assertLess(abs(info['duration']-12),.05)
        original,rendered=pcm(FIXTURE/'narration.wav'),pcm(out)
        quiet=np.ones(len(rendered),dtype=bool)
        for cue in self.cues:
            a,b=cue.start_ms*16,cue.end_ms*16
            self.assertGreater(float(np.corrcoef(original[a:b],rendered[a:b])[0,1]),.95)
            quiet[max(0,a-1024):b+1024]=False
        self.assertLess(float(np.abs(rendered[quiet]).max()),50)

    def test_reference_timing_only_unlocked(self):
        late=parse_srt((FIXTURE/'late_250ms.srt').read_text(encoding='utf-8-sig'))
        proposed=propose(late,self.cues,locked={1})
        self.assertEqual([p.row for p in proposed],[0,2])
        for p in proposed:
            self.assertEqual((p.start_ms,p.end_ms),(self.cues[p.row].start_ms,self.cues[p.row].end_ms))
            self.assertEqual(p.start_ms-late[p.row].start_ms,-250)

    def test_reference_geometry_routes_missing_cue(self):
        # The speech regions here are reference-derived, not VAD output.
        spans=[(c.start_ms,c.end_ms) for c in self.cues]
        coverage={'speech_spans':[(16*a,16*b) for a,b in spans]}
        missing=[self.cues[0],self.cues[2]]
        status=completion_status(spans,missing);quality=final_quality(missing,coverage)
        self.assertEqual(status['gaps'],(spans[1],))
        self.assertEqual(quality['all_residual']['samples'],991*16)
        self.assertEqual(quality['recommended_action'],'recover_missing_regions')
        full=final_quality(self.cues,coverage)
        self.assertEqual(full['all_residual']['samples'],0)
        self.assertEqual(full['recommended_action'],'review_original_audio')

if __name__=='__main__':unittest.main()
