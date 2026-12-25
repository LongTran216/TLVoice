import json,os,shutil,tempfile,unittest,wave
from pathlib import Path
from threading import Event
from unittest.mock import patch
from vnvoice import studio_sessions as ss
from vnvoice.session_integrity import ClipEvidence, publish
from vnvoice.production_runtime import ProjectLock


def write(path,value,n=8003,rate=8000):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,rate,0,'NONE',''))
        w.writeframes((value.to_bytes(2,'little',signed=True)+(-value).to_bytes(2,'little',signed=True))*(n//2)+value.to_bytes(2,'little',signed=True)*(n%2))


class Session(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.calls=[]
        self.turns=[ss.Turn('Lan',x,'__default__') for x in ('một','hai','ba')]
        def synth(text,output,**kwargs):
            self.calls.append(text)
            self.assertTrue(kwargs['verify_signal'])
            write(output,1000+sum(map(ord,text)))
        p=patch.object(ss,'synthesize_long',synth)
        p.start();self.addCleanup(p.stop)
        p=patch('vnvoice.narration_content_cache.local_model_profile',return_value='fixture')
        p.start();self.addCleanup(p.stop)

    def render(self,**kwargs):
        return ss.render_session(self.turns,self.root,**kwargs)

    def test_exact_pcm(self):
        events=[]
        r=self.render(progress=lambda *args:events.append(args))
        with wave.open(r['wav']) as f:
            self.assertEqual(f.getnframes(),24009)
            data=f.readframes(24009)
        parts=[]
        for path in r['segments']:
            with wave.open(path) as f:parts.append(f.readframes(8003))
        self.assertEqual(data,b''.join(parts))
        self.assertIn('00:00:02,001 --> 00:00:03,001',Path(r['srt']).read_text(encoding='utf-8-sig'))
        self.assertEqual(events[-1][0],events[-1][1])
        self.assertTrue(all(i<n for i,n,_ in events[:-1]))
        self.assertEqual(self.render()['reused'],3)
        self.assertEqual(len(self.calls),3)

    def test_tamper(self):
        r=self.render()
        second=Path(r['segments'][1])
        stamp=second.stat()
        write(second,400)
        os.utime(second,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
        self.assertEqual(self.render()['synthesized'],1)
        self.assertEqual(self.calls[3:],['hai'])
        second.write_bytes(second.read_bytes()[:-50])
        self.assertEqual(self.render()['reused'],2)
        self.assertEqual(self.calls[4:],['hai'])

    def test_receipt(self):
        r=self.render()
        Path(r['segments'][0]).with_suffix('.json').write_text('bad')
        self.assertEqual(self.render()['synthesized'],1)

    def test_silence(self):
        with patch.object(ss,'synthesize_long',lambda text,p,**kw:write(p,0)):
            with self.assertRaisesRegex(ValueError,'Câu 1'):self.render()
        self.assertFalse(list(self.root.rglob('full.wav')))

    def test_cancel(self):
        stop=Event()
        with self.assertRaises(ss.Cancelled):
            self.render(cancel=stop,progress=lambda i,*_:stop.set() if i==2 else None)
        self.assertFalse(list(self.root.rglob('full.wav')))
        self.assertEqual(self.render()['reused'],2)
        self.assertEqual(self.calls,['một','hai','ba'])

    def test_source_change(self):
        def mutate(i,*_):
            if i==3:write(next(self.root.rglob('line_00001.wav')),200)
        with self.assertRaises(RuntimeError):self.render(progress=mutate)
        self.assertFalse(list(self.root.rglob('full.wav')))

    def test_repeat(self):
        with patch.object(ss,'synthesize_long',lambda text,p,**kw:write(p,800)):
            self.assertEqual(self.render()['repeated_pcm'],[[1,2],[1,3]])

    def test_optional_review(self):
        report=dict(chunks=[dict(review=x) for x in [False,True,False]])
        with patch('vnvoice.model_manager.inspect_model',return_value={'ready':True}),patch('vnvoice.speech_verification.review_chunks',return_value=report) as review:
            r=self.render(verify_transcript=True)
            self.assertEqual(r['review_rows'],[2])
            review.assert_called_once()
            self.assertEqual(json.loads(Path(r['transcript']).read_text()),report)

    def test_missing_model(self):
        with patch('vnvoice.model_manager.inspect_model',return_value={'ready':False}):
            with self.assertRaisesRegex(RuntimeError,'Whisper'):self.render(verify_transcript=True)
        self.assertFalse(self.calls)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg')
    def test_mp3(self):
        self.assertGreater(Path(self.render(export_mp3=True)['mp3']).stat().st_size,44)

    def test_failed_encode(self):
        r=self.render()
        root=Path(r['folder'])
        prior={p:p.read_bytes() for p in (root/'session.json',root/'full.wav',root/'captions.srt')}
        with patch.object(ss,'transcode_audio',side_effect=RuntimeError('codec')):
            with self.assertRaisesRegex(RuntimeError,'codec'):self.render(export_mp3=True)
        self.assertTrue(all(p.read_bytes()==v for p,v in prior.items()))

    def test_failed_rename(self):
        tmp=self.root/'tmp'
        tmp.mkdir()
        for p in ['a','b']:
            (tmp/p).write_text('new')
            (self.root/p).write_text('old')
        real=os.replace
        def fail(a,b):
            if a==tmp/'b':raise PermissionError('busy')
            real(a,b)
        with patch('os.replace',fail):
            with self.assertRaises(PermissionError):publish([tmp/'a',tmp/'b'],self.root)
        self.assertTrue(all((self.root/p).read_text()=='old' for p in ['a','b']))

    def test_lock(self):
        r=self.render()
        lock=ProjectLock(Path(r['folder'])/'.session.lock')
        lock.acquire()
        try:
            with self.assertRaises(RuntimeError):self.render()
        finally:lock.release()

    def test_chapter_frames(self):
        from vnvoice import book_jobs
        source=self.root/'book.txt'
        source.write_text('Chương 1\nMột câu.\nChương 2\nCâu hai.\nChương 3\nCâu cuối.',encoding='utf-8')
        def make(text,path,**kw):
            write(path,2000)
            return str(path)
        with patch.object(book_jobs,'synthesize_long',side_effect=make) as fn:
            for _ in range(2):
                root=Path(book_jobs.run_audiobook(source,self.root/'book',voice=''))
                state=json.loads((root/'audiobook.json').read_text())
                self.assertEqual([(r['start_ms'],r['end_ms']) for r in state['chapter_timeline']],
                                 [(0,1000),(1000,2001),(2001,3001)])
                self.assertEqual([r['frames'] for r in state['files']],[8003]*3)
            self.assertEqual(fn.call_count,3)

    def test_reference_change(self):
        ref=self.root/'ref.wav'
        write(ref,1000)
        self.turns=[ss.Turn('Lan','một','voice')]
        with patch('vnvoice.db.get_voice',return_value={'reference_path':str(ref)}):
            a=self.render()
            st=ref.stat()
            write(ref,2000)
            os.utime(ref,ns=(st.st_atime_ns,st.st_mtime_ns))
            b=self.render()
            self.assertNotEqual(a['folder'],b['folder'])
            self.assertEqual(b['reused'],0)

    def test_clip_pairs(self):
        tracker=ClipEvidence()
        for i,text,start in [(1,'a',0),(2,'a',100),(3,'b',200),(4,'b',250)]:
            tracker.record(b'digest',i,text,start,start+100)
        self.assertEqual([(p['first'],p['second'],p['overlap_frames']) for p in tracker.pairs],[(2,3,0),(3,4,50)])


if __name__=='__main__': unittest.main(verbosity=2)
