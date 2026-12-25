import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace as S
from vnvoice.asr_recovery import recover_gaps
from vnvoice.inference_director import InferenceDirector
from vnvoice.asr_checkpoint import prune_cache


class Model:
    def __init__(self, fail=None, disagree=False):
        self.calls = []
        self.fail = fail
        self.disagree = disagree

    def transcribe(self, samples, **opts):
        self.calls.append(opts['beam_size'])
        if len(self.calls) == self.fail:
            raise InterruptedError()
        text = 'xin chào' if not self.disagree or len(self.calls) == 1 else 'tạm biệt'
        row = S(start=0., end=len(samples)/16000, text=text, words=[],
                no_speech_prob=.05, avg_logprob=-.2, compression_ratio=1.)
        return iter([row]), None


def audio(path, sample=12000):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,16000,0,'NONE',''))
        w.writeframes(sample.to_bytes(2,'little') * 160000)


class Gap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root/('a'*64)/('gap-'+'b'*32)
        self.wav = self.root/'input.wav'
        audio(self.wav)

    def recover(self, model, beam=4, lang='vi', pos=0, director=None):
        self.report = {}
        return recover_gaps(model,self.wav,[],lang,10,{'beam_size':beam},
            speech_spans=[(pos,pos+16000)],checkpoint=self.stage,
            report=self.report,inference=director)

    def test_resume(self):
        with self.assertRaises(InterruptedError):
            self.recover(Model(fail=2))
        d = InferenceDirector(10)
        with d.attempt('previous',3):
            pass
        m = Model()
        self.assertEqual(self.recover(m,director=d)[0].text,'xin chào')
        self.assertEqual(m.calls,[6])
        self.assertEqual(self.report['pass_hits'],1)
        self.assertEqual(d.report['audio_seconds'],4)
        self.assertEqual(self.recover(Model(fail=1),director=d)[0].end,1)
        self.assertEqual(self.report['pass_hits'],2)
        self.assertEqual(self.report['audio_seconds'],0)

    def test_distinct(self):
        m = Model(disagree=True)
        self.assertEqual(self.recover(m,10),[])
        self.assertEqual(m.calls,[10,8])
        # RC1010 retains both valid but disagreeing hypotheses; neither is accepted.
        self.assertEqual(len(list(self.stage.glob('*.json'))),2)
        self.assertEqual(self.recover(Model(fail=1),10),[])
        self.assertEqual(self.report['unresolved'],1)

    def test_identity(self):
        self.recover(Model())
        for params in [dict(pos=16000),dict(lang='zh'),dict(beam=5)]:
            self.recover(Model(),**params)
            self.assertEqual(self.report['calls'],2)
        audio(self.wav,13000)
        self.recover(Model())
        self.assertEqual(self.report['calls'],2)
        self.stage = self.root/('c'*64)
        self.recover(Model())
        self.assertEqual(self.report['calls'],2)

    def test_damage(self):
        self.recover(Model())
        for p in self.stage.glob('*.json'):
            p.write_text('{')
        self.recover(Model())
        self.assertEqual(self.report['calls'],2)
        self.assertEqual(prune_cache(self.root,self.root/'other',max_bytes=0),2)

    def test_no_budget(self):
        d = InferenceDirector(10)
        with d.attempt('previous',3):
            pass
        self.assertEqual(self.recover(Model(fail=1),director=d),[])
        self.assertEqual(self.report['budget_denied'],1)
        self.assertFalse(self.stage.exists())

    def test_limited_cache_probe(self):
        d = InferenceDirector(10)
        with d.attempt('previous',4):
            pass
        stats = {}
        spans = [(i*16000,i*16000+8000) for i in range(10)]
        result = recover_gaps(Model(fail=1),self.wav,[],'vi',10,{'beam_size':4},
            speech_spans=spans,checkpoint=self.stage,inference=d,report=stats,max_candidates=2)
        self.assertEqual(result,[])
        self.assertEqual(stats['cache_only_probes'],2)
        self.assertEqual(stats['calls'],0)

    def test_benchmark(self):
        spans = [(i*16000,i*16000+12000) for i in range(8)]
        expected = None
        for label,fail,calls,hits in [('cold',None,16,0),('warm',1,0,16)]:
            report = {}
            rows = recover_gaps(Model(fail),self.wav,[],'vi',10,{'beam_size':4},
                speech_spans=spans,checkpoint=self.stage,report=report,fraction=2)
            actual = [(r.start,r.end,r.text) for r in rows]
            self.assertEqual(len(rows),8)
            if expected is not None:
                self.assertEqual(actual,expected)
            expected = actual
            self.assertEqual((report['calls'],report['pass_hits']),(calls,hits))
            print(label,report)


if __name__ == '__main__':
    unittest.main()
