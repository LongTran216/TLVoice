"""RC1086 acceptance closure: execution contracts, sample coverage and PCM safety."""
import json
from pathlib import Path
import random
import tempfile
import unittest
import wave
import sys
from types import SimpleNamespace as S

ROOT = Path(__file__).resolve().parents[1]
from vnvoice.speech_workspace import SpeechIntervalIndex
from vnvoice.cue_review_context import core_text
from vnvoice.multi_evidence_recognition import supported_core_text, acoustic_cue_priorities
from vnvoice.subtitle_deep_review import plan_evidence_review
from vnvoice.video_tools import Cue
from vnvoice.acceptance_suite import plan

class CoverageTests(unittest.TestCase):
    def test_prefix_exact_parity_random(self):
        r=random.Random(1086)
        for _ in range(60):
            spans=[(a,a+r.randrange(1,300)) for a in (r.randrange(0,5000) for _ in range(80))]
            index=SpeechIntervalIndex(spans)
            self.assertIsNone(index._cumulative)
            for _ in range(70):
                a,b=sorted((r.randrange(-100,5500),r.randrange(-100,5500)))
                old=sum(max(0,min(b,y)-max(a,x)) for x,y in index.visible(a,b))
                self.assertEqual(index.covered_ms(a,b),old)
            self.assertIsNotNone(index._cumulative)

    def test_empty_touching_and_reversed(self):
        index=SpeechIntervalIndex([(5,10),(10,15),(20,30)])
        for a,b,n in [(0,5,0),(0,10,5),(15,20,0),(14,21,2),(15,15,0),(30,5,0),(-2,99,20)]:
            self.assertEqual(index.covered_ms(a,b),n)
        self.assertEqual(SpeechIntervalIndex().covered_ms(0,20),0)

    def test_malformed_map_is_not_acoustic_evidence(self):
        cues=[Cue(i*3000,(i+1)*3000,'普通的话') for i in range(6)]
        for bad in (123,True,'invalid',[None],[(0,True)],[(0,18001)]):
            self.assertEqual(acoustic_cue_priorities(cues,bad,18000),{})
            result=plan_evidence_review(cues,bad,18000,(),(),{'mode':'adaptive'},'zh')
            self.assertFalse(any('within_cue_sparse_relative' in why or 'speech_text_sparse' in why
                                 for why in result['reasons'].values()))

class CoreTests(unittest.TestCase):
    def test_malformed_core_returns_unknown(self):
        for row in (None,S(start='0',end=1,text='word'),S(start=True,end=2,text='word'),
                    S(start=0,end=1,text='word',words=5),S(start=0,end=1,text=None),
                    S(start=0,end=10**400,text='word'),S(start=0,end=1,text='word',avg_logprob='bad')):
            self.assertEqual(core_text([row],0,1000),'')
        self.assertEqual(core_text(None,0,1000),'')
        self.assertEqual(core_text([],False,1000),'')
        self.assertEqual(core_text([],0,10**400),'')
        self.assertEqual(core_text([],1000,500),'')

    def test_generator_does_not_bypass_raw_audio_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav=Path(tmp)/'mixed.wav'
            with wave.open(str(wav),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''))
                f.writeframes(b'\x01\x00'*8000+bytes(16000))
            row=S(start=0,end=1,text='real ghost',words=[
                S(start=.1,end=.4,word='real',probability=.9),
                S(start=.6,end=.9,word=' ghost',probability=.9)])
            self.assertEqual(supported_core_text(wav,iter([row]),0,1000),'')
            valid=S(start=.1,end=.4,text='real',words=[])
            self.assertEqual(supported_core_text(wav,iter([valid]),0,1000),'real')

class AcceptanceTests(unittest.TestCase):
    def test_manifest_rescan_is_explicit_and_typed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for name in ('a.wav','a.srt'):
                (p/name).touch()
            manifest={'repeats':1,'defaults':{'recall':True,'rescan_gaps':True},
                      'clips':[dict(id='test',source='a.wav',reference='a.srt',options={'language':'vi'})]}
            self.assertIn('--rescan-gaps',plan(manifest,p)[0]['flags'])
            manifest['clips'][0]['options']['rescan_gaps']=False
            self.assertNotIn('--rescan-gaps',plan(manifest,p)[0]['flags'])
            manifest['clips'][0]['options']['rescan_gaps']='true'
            with self.assertRaises(ValueError):
                plan(manifest,p)

    def test_source_gate_does_not_promote_skips(self):
        sys.path.insert(0,str(ROOT/'scripts'))
        try:
            from verify_rc1086 import unittest_result, SOURCE_GROUPS
            self.assertIn('test_rc1086_within_cue', SOURCE_GROUPS['within_cue'])
            row=dict(status='passed',exit_code=0)
            self.assertTrue(unittest_result(row,'Ran 7 tests in 1s\n\nOK\n')['passed'])
            for output in ('Ran 0 tests in 1s\nOK\n','Ran 7 tests in 1s\nOK (skipped=1)\n',
                           'Ran 7 tests in 1s\nFAILED\n','OK\n'):
                self.assertFalse(unittest_result(row,output)['passed'])
        finally:
            sys.path.pop(0)

    def test_lock_required_for_build_and_offline_install(self):
        install=(ROOT/'scripts/install.ps1').read_text()
        build=(ROOT/'portable_build/build_portable.ps1').read_text()
        self.assertIn('Offline installation requires the exact release uv.lock',install)
        self.assertIn('Offline installation must not resolve dependencies',install)
        self.assertIn('uv lock --check --python 3.11',build)
        self.assertIn("'sync','--locked'",build)
        self.assertIn('--require-lock', (ROOT/'VERIFY_RC1086_FULL.bat').read_text())
        self.assertIn('dependency_lock', (ROOT/'scripts/production_acceptance.py').read_text())

if __name__=='__main__':
    unittest.main()
