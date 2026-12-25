"""No native engines, credentials or network required."""
import unittest,wave,tempfile,threading
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace as S
import numpy as np
from vnvoice.recognition_loop_guard import loop_risk,loop_evidence
from vnvoice.recognition_evidence_audit import review_hints
from vnvoice.adaptive_asr import suspicious
from vnvoice.recovery_candidate_gate import signal_cues
from vnvoice.recovery_stop import report_incomplete,balanced_attempt_complete
from vnvoice.recovery_attempt_evidence import candidate_conflicts,balanced_windows
from vnvoice.multi_evidence_recognition import assess_views,resolve_review
from vnvoice.cue_review_context import core_text
from vnvoice.independent_content import valid_text
from vnvoice.video_tools import Cue
LOOP='Bây giờ, '*7

class Tests(unittest.TestCase):
    def test_languages(self):
        for text in (LOOP,'寂寞'*5,'小夕 '*5,'tổng '*7,'四、'*7,'12 34 '*5):
            self.assertTrue(loop_risk(text),text)
    def test_normal(self):
        for text in ('Không, không, không!','小夕，小夕，你在哪？','tổng cộng 7 lần','Bây giờ và bây giờ thôi','bây bay bây bay',None,''):
            self.assertFalse(loop_risk(text),text)
    def test_evidence_position(self):
        self.assertEqual(loop_evidence('a b c '+('xin chào '*5))['start_unit'],3)
    def test_initial_audit(self):
        self.assertTrue(suspicious(S(text=LOOP)))
        self.assertTrue(any('kéo dài' in h for h in review_hints(LOOP,0,1000,'vi')))
    def test_same_model_agreement_not_enough(self):
        self.assertEqual(assess_views(LOOP,LOOP),('','confirmation_required'))
        self.assertEqual(assess_views('cũ',LOOP,LOOP),('','unresolved_conflict'))
        self.assertEqual(resolve_review('cũ',LOOP,LOOP),('','unresolved_conflict'))
        self.assertEqual(resolve_review('cũ','mới','mới'),('mới','candidate_agreement'))
    def test_cross_segment_core(self):
        rows=[S(start=i/10,end=(i+1)/10,text='bây giờ',words=[]) for i in range(5)]
        text=core_text(rows,0,1000)
        self.assertTrue(loop_risk(text))
        self.assertEqual(assess_views('original',text),('','confirmation_required'))
    def test_adjacent_loop_pending(self):
        from vnvoice.recognition_loop_guard import adjacent_loop_indices
        cues=[Cue(i*100,(i+1)*100,'小夕') for i in range(5)]
        self.assertEqual(adjacent_loop_indices(cues),set(range(5)))
        cues[3].start_ms+=1000;cues[3].end_ms+=1000
        self.assertEqual(adjacent_loop_indices(cues),set())
    def test_independent_text(self):
        pcm=np.ones(16000,dtype=np.float32)
        self.assertEqual(valid_text(S(text=LOOP),'zipformer-vi',pcm),'')
        self.assertEqual(valid_text(S(text='你好',event='speech',timestamps=1),'sensevoice',pcm),'')
        self.assertEqual(valid_text(S(text='你好',event='speech',timestamps=[.2]),'sensevoice',pcm),'你好')
    def test_pcm_guard_pending(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav'
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*16000)
            report={}
            original=Cue(0,500,LOOP)
            okay=Cue(500,1000,'xin chào')
            with wave.open(str(p),'rb') as f:
                self.assertEqual(signal_cues(f,[original,okay],report=report),[okay])
            self.assertEqual(original.text,LOOP)
            self.assertEqual(report['loop_candidate_windows'],[(0,500)])
            self.assertTrue(report_incomplete(report))
    def test_attempt_proof(self):
        targets=[(0,500),(1000,1500)]
        packed=dict(attempt_schema=1,primary_attempted=targets,pcm_zero_windows=[],deferred=0,loop_candidates_deferred=1,loop_candidate_windows=[targets[0]])
        deep=dict(attempt_schema=1,context_attempted=targets,pcm_zero_windows=[],context_deferred=[],deferred=0)
        self.assertFalse(balanced_attempt_complete('balanced',targets,targets,packed,deep))
        self.assertEqual(balanced_windows('balanced',targets,targets,packed,deep,[]),[targets[1]])
        packed['loop_candidate_windows_truncated']=True
        self.assertIsNone(candidate_conflicts([packed],targets))
    def test_cancel(self):
        e=threading.Event();e.set()
        with self.assertRaises(InterruptedError):signal_cues(None,[Cue(0,1000,LOOP)],cancel=e)
    def test_vi_no_model_without_vad(self):
        from vnvoice.independent_gap_review import independent_review
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav'
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*16000)
            with patch('vnvoice.chinese_asr.resolve_gap_verifier',return_value=('zipformer-vi',{'path':'mock'},'')),patch('vnvoice.chinese_asr.create_recognizer') as model,patch('vnvoice.contextual_denoise.contextual_view',return_value=(np.ones(8000),'raw')),patch('vnvoice.acoustic_rescue.vad_support',return_value=False):
                with wave.open(str(p),'rb') as f:out=independent_review(f,[(0,500)],[],'vi','zipformer-vi')
                model.assert_not_called()
                self.assertEqual(out.independent_report['deferred'],1)
    def test_independent_repetition_stays_pending(self):
        from vnvoice.independent_gap_review import independent_review
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav'
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*16000)
            rec=S(create_stream=lambda:S(accept_waveform=lambda *_:None,result=S(text='寂寞'*10,event='speech')),decode_stream=lambda *_:None)
            with patch('vnvoice.chinese_asr.resolve_gap_verifier',return_value=('sensevoice',{'path':'mock'},'')),patch('vnvoice.chinese_asr.create_recognizer',return_value=rec):
                with wave.open(str(p),'rb') as f:out=independent_review(f,[(0,500)],[],'zh','sensevoice')
                self.assertEqual(list(out),[])
                self.assertEqual(out.independent_report['untrusted_candidates'],1)
                self.assertEqual(out.independent_report['remaining'],1)
                self.assertTrue(report_incomplete(out.independent_report))

class AcousticTests(unittest.TestCase):
    def setUp(self):
        t=np.arange(-6400,16000+6400)/16000
        self.tone=(.10*np.sin(2*np.pi*330*t)+.06*np.cos(2*np.pi*660*t)).astype(np.float32)
        self.speech=(.03*np.sin(2*np.pi*1234*t[6400:-6400])).astype(np.float32)
        self.raw=self.speech+self.tone[6400:-6400]
    def test_coherence_improves_signal(self):
        from vnvoice.contextual_denoise import coherent_background
        result=coherent_background(self.raw,self.tone[:6400],self.tone[-6400:])
        self.assertEqual(result.shape,self.raw.shape)
        self.assertLess(np.linalg.norm(result-self.speech),.2*np.linalg.norm(self.raw-self.speech))
    def test_phase_mismatch_and_nonstationary_no_subtraction(self):
        from vnvoice.contextual_denoise import coherent_background
        l,r=self.tone[:6400],self.tone[-6400:]
        self.assertTrue(np.array_equal(coherent_background(self.raw,l,-r),self.raw))
        self.assertTrue(np.array_equal(coherent_background(self.raw,l,np.zeros_like(r)),self.raw))
    def test_noisy_timing_rejects_malformed(self):
        from vnvoice.contextual_denoise import proposed_start
        self.assertEqual(proposed_start([340],[(320,850)],[(350,860)],1000,2000,1000,2000),1240)
        for bad in ([True],[float('nan')],[-3],[500,340],None):
            self.assertEqual(proposed_start(bad,[(320,850)],[(350,860)],1000,2000,1000,2000),1000)
        for bad in ([(320,850),(400,900)],[(320,)],[(True,850)],[(320,float('inf'))]):
            self.assertEqual(proposed_start([340],bad,[(350,860)],1000,2000,1000,2000),1000)
    def test_vad_flank_blocks_contextual_view(self):
        from vnvoice.contextual_denoise import contextual_view
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'tone.wav'
            audio=np.r_[self.tone[:6400],self.raw,self.tone[-6400:]]
            with wave.open(str(p),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(np.round(audio*32768).astype('<i2').tobytes())
            with wave.open(str(p),'rb') as f,patch('vnvoice.acoustic_rescue.vad_support',return_value=False):
                y,route=contextual_view(f,400,1400)
                self.assertEqual(route,'two_flank_coherent_tone')
            with wave.open(str(p),'rb') as f,patch('vnvoice.acoustic_rescue.vad_support',return_value=True):
                y,route=contextual_view(f,400,1400)
                self.assertEqual(route,'raw')

class CorpusTests(unittest.TestCase):
    def test_long_corpus_gate(self):
        from vnvoice.rc1086_long_corpus import verify_long_corpus
        manifest={'defaults':{'method':'asr'},'clips':[{'id':n,'source':n+'.mp4','options':{'language':n},'reference_verified':True,'reference_origin':'human review'} for n in ('zh','vi')]}
        pre={'clips':[{'id':n,'duration_ms':900000} for n in ('vi','zh')]}
        self.assertEqual(verify_long_corpus(manifest,pre,video_probe=lambda _:True)['status'],'ready_for_review')
        pre['clips'][0]['duration_ms']=899999
        self.assertEqual(verify_long_corpus(manifest,pre,video_probe=lambda _:True)['status'],'blocked')
        pre['clips'][0]['duration_ms']=900000
        manifest['clips'][0]['reference_verified']=False
        self.assertEqual(verify_long_corpus(manifest,pre,video_probe=lambda _:True)['status'],'blocked')
        manifest['clips'][0]['reference_verified']=True
        self.assertEqual(verify_long_corpus(manifest,pre,video_probe=lambda _:False)['status'],'blocked')

if __name__=='__main__':unittest.main()
