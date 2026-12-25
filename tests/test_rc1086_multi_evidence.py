"""Real WAV, scripted decoder; never treat scripted text as model accuracy."""
import unittest
import wave
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as S
from unittest.mock import patch
from vnvoice.multi_evidence_recognition import assess_views, confirmation_options, lexical_risk, cue_priorities, full_scan_needed
from vnvoice.video_tools import Cue, parse_srt
from vnvoice.subtitle_deep_review import plan_evidence_review
from vnvoice.completion_guidance import attach_guidance
from vnvoice.recognition_presets import recognition_preset

FIX=Path(__file__).parent/'media/rc52/narration.wav'

class EvidenceTests(unittest.TestCase):
    def test_language_preserved(self):
        self.assertIsNone(recognition_preset('precision',lambda _:{'ready':True},lambda _:{'ready':False})['language'])
    def test_consensus(self):
        self.assertEqual(assess_views('old','new','new!'),('new','candidate_agreement'))
        self.assertEqual(assess_views('old','new','different'),('','unresolved_conflict'))
        self.assertEqual(assess_views('old','new'),('','confirmation_required'))
        self.assertEqual(assess_views('old','OLD!'),('OLD!','original_agreement'))
        self.assertEqual(assess_views('old','','old'),('old','original_agreement'))
        self.assertEqual(assess_views('old','','new'),('','unresolved_conflict'))
    def test_distinct_options(self):
        for beam in range(1,11):
            old=dict(beam_size=beam,patience=1.,cpu_threads=2)
            new=confirmation_options(old)
            self.assertNotEqual(old['beam_size'],new['beam_size'])
            self.assertEqual(new['cpu_threads'],2)
    def test_weak_word(self):
        row=S(start=0,end=1,text='wait here',avg_logprob=-.7,words=[S(start=0,end=.4,word='wait',probability=.4),S(start=.4,end=.8,word=' here',probability=.9)])
        self.assertTrue(lexical_risk(row,'en'))
        row.avg_logprob=-.1
        self.assertFalse(lexical_risk(row,'en'))
    def test_full_scan(self):
        self.assertTrue(full_scan_needed({'mode':'gap_scan'},[]))
        self.assertFalse(full_scan_needed({'mode':'gap_scan','full_scan_attempted':True},[]))
        self.assertFalse(full_scan_needed({'mode':'adaptive'},[]))
        self.assertFalse(full_scan_needed({},None))
    def test_priority_exact_snapshot(self):
        cues=[Cue(0,1000,'first sentence'),Cue(2000,3000,'second sentence')]
        stamp=dict(schema=1,signature=[1],mode='adaptive',duration_ms=4000,spans_ms=[(0,1000),(2000,3000)])
        quality=dict(recommended_action='review_original_audio',reason_codes=['lexical_review'],review_targets=dict(regions_samples=[[32000,48000]]))
        stamp=attach_guidance(stamp,cues,quality)
        self.assertIn(1,cue_priorities(cues,stamp,'en'))
        cues[1].text='edited sentence'
        self.assertNotIn(1,cue_priorities(cues,stamp,'en'))
    def test_reserved_budget_and_protection(self):
        cues=[Cue(i*30000,i*30000+25000,'ordinary sentence') for i in range(6)]
        plan=plan_evidence_review(cues,[(c.start_ms,c.end_ms) for c in cues],180000,{0},{1:'match'},dict(mode='adaptive'),'en')
        self.assertLessEqual(plan['decode_seconds'],120)
        self.assertEqual(len(plan['regions']),2)
        self.assertTrue({i for i,_,_ in plan['regions']}.isdisjoint({0,1}))

def run_worker(source, regions, originals, responses, *, legacy=False, cache=False, repeat=False, context=None):
    """Exercise actual regional transcribe and callback with real PCM and fake model."""
    from vnvoice import region_asr, model_manager, decoded_audio_cache
    calls=[]
    with TemporaryDirectory() as tmp:
        model=Path(tmp)/'model';model.mkdir();(model/'config.json').write_text('{}')
        class Model:
            def transcribe(self, audio, **kw):
                text=responses[len(calls)]
                calls.append(dict(samples=len(audio),beam=kw['beam_size']))
                duration=len(audio)/16000
                rows=[] if not text else [S(start=.01,end=duration-.01,text=text,words=[],avg_logprob=-.2,no_speech_prob=.05,compression_ratio=1.)]
                return iter(rows),S(language=kw['language'])
        with patch.object(model_manager,'inspect_model',return_value=dict(ready=True,path=str(model))),patch.object(decoded_audio_cache,'prepare_audio',side_effect=lambda src,dst,**kw:shutil.copyfile(src,dst)),patch.object(region_asr._LazyRegionModel,'transcribe',side_effect=Model().transcribe):
            kwargs={} if legacy else dict(original_texts=originals)
            if context is not None: kwargs["context_bounds"]=context
            stats={}
            result=region_asr.recognize_cue_regions.__wrapped__(source,regions,'en','small',5,'',Path(tmp)/'cache' if cache else None,skip_exact_silence=True,review_stats=stats,**kwargs)
            if repeat:
                again=region_asr.recognize_cue_regions.__wrapped__(source,regions,'en','small',5,'',Path(tmp)/'cache',skip_exact_silence=True,review_stats=stats,**kwargs)
                if again!=result:raise AssertionError((result,again))
    return result,calls,stats

class WorkerTests(unittest.TestCase):
    def test_han_segmentation_does_not_trigger_confirmation(self):
        from vnvoice.cue_review_context import core_text
        rows=[S(start=.1,end=.4,text='你好',words=[]),S(start=.4,end=.8,text='世界',words=[])]
        text=core_text(rows,0,1000)
        self.assertEqual(text,'你好世界')
        self.assertEqual(assess_views('你好世界',text),('你好世界','original_agreement'))
        rows[0].text='12';rows[1].text='34'
        self.assertEqual(core_text(rows,0,1000),'12 34')
    def test_raw_agreement_only_one_call(self):
        result,calls,_=run_worker(FIX,[(0,500,960)],{0:'Wait here.'},['Wait here.'])
        self.assertEqual(result,[(0,'Wait here.')]);self.assertEqual(len(calls),1)
    def test_agreed_correction_two_calls(self):
        result,calls,stats=run_worker(FIX,[(0,500,960)],{0:'Wait there.'},['Wait here.','Wait here.'])
        self.assertEqual(result,[(0,'Wait here.')]);self.assertEqual(len(calls),2)
        self.assertNotEqual(calls[0]['beam'],calls[1]['beam']);self.assertEqual(stats['candidate_agreement'],1)
    def test_conflict_not_published(self):
        result,calls,stats=run_worker(FIX,[(0,500,960)],{0:'Wait here.'},['Wait there.','Wait here.'])
        self.assertEqual(result,[(0,'')]);self.assertEqual(stats['unresolved_conflict'],1)
    def test_empty_retry(self):
        result,calls,_=run_worker(FIX,[(0,500,960)],{0:'Wait here.'},['','Wait here.'])
        self.assertEqual(result,[(0,'Wait here.')]);self.assertEqual(len(calls),2)
    def test_zero_token_inside_nonzero_cue(self):
        from vnvoice.multi_evidence_recognition import supported_core_text
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'mixed.wav'
            with wave.open(str(path),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(b'\x01\x00'*8000+bytes(16000))
            row=S(start=0,end=1,text='real ghost',words=[S(start=0,end=.4,word='real',probability=.9),S(start=.6,end=.9,word=' ghost',probability=.9)],avg_logprob=-.1,no_speech_prob=.1)
            self.assertEqual(supported_core_text(path,[row],0,1000),'')
    def test_primary_route_moderately_weak_word(self):
        from vnvoice.pipeline_recovery import recover_selectively
        from test_rc1080_acoustic_recovery import Engine,row
        original=row(.5,.96,'Wait there.',-.7)
        original.words=[S(start=.5,end=.7,word='Wait',probability=.4),S(start=.7,end=.96,word=' there.',probability=.9)]
        m=Engine([[row(.01,.4,'Wait here.')]])
        out,report=recover_selectively(m,FIX,[original],'en',.96,{'beam_size':3},[(8000,15360)],high_recall=True,adaptive_gaps=True)
        self.assertEqual(len(report['multi_evidence_lexical_targets']),1)
        self.assertEqual(out[0].text,'Wait there.')
        self.assertTrue(report['uncertain_existing'])
    def test_confirmation_cache_distinct_and_reusable(self):
        result,calls,stats=run_worker(FIX,[(0,500,960)],{0:'Wait there.'},['Wait here.','Wait here.'],cache=True,repeat=True)
        self.assertEqual(result,[(0,'Wait here.')])
        self.assertEqual(len(calls),2)
        self.assertEqual(stats['cached'],2)
    def test_confirmation_uses_core_after_supported_context(self):
        from vnvoice import region_asr, model_manager, decoded_audio_cache
        with TemporaryDirectory() as tmp:
            model=Path(tmp)/'model';model.mkdir();(model/'config.json').write_text('{}')
            calls=[]
            def decode(lazy,wav,chunks,language,opts,hints,cancel,**kw):
                calls.extend(chunks)
                rows=[S(start=.55,end=.9,text='Wait here.',words=[],avg_logprob=-.2,no_speech_prob=.05)]
                if kw.get('chunk_callback'):
                    for a,b in chunks: kw['chunk_callback'](a,b,rows)
                return rows,language
            with patch.object(model_manager,'inspect_model',return_value=dict(ready=True,path=str(model))),patch.object(decoded_audio_cache,'prepare_audio',side_effect=lambda src,dst,**kw:shutil.copyfile(src,dst)),patch.object(region_asr,'transcribe',side_effect=decode):
                result=region_asr.recognize_cue_regions.__wrapped__(FIX,[(0,500,960)],'en','small',context_bounds={0:(150,960)},original_texts={0:'Wait there.'})
            self.assertEqual(result,[(0,'Wait here.')])
            self.assertEqual(calls,[(2400,15360),(8000,15360)])
    def test_zero_pcm(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'zero.wav'
            with wave.open(str(path),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''));f.writeframes(bytes(32000))
            result,calls,stats=run_worker(path,[(0,0,1000)],{0:'Wait here.'},[])
            self.assertEqual(result,[(0,'')]);self.assertFalse(calls)
            self.assertEqual(stats, {'groups':1,'cached':0,'inferred':0,'silent':1,'unresolved_exact_silence':1})
if __name__=='__main__':unittest.main()
