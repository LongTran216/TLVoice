"""Real FFmpeg PCM and libsndfile decoding; model outputs are simulated."""
import json
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from vnvoice import __version__, speech_map_cache as vad, speaker_result_cache as speaker


def main():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        paths=[root/f'a{i}.wav' for i in range(3)]
        for i,p in enumerate(paths):
            subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','sine=frequency=440:sample_rate=16000:duration=3','-ac','1','-c:a','pcm_s16le','-metadata',f'comment=metadata variant {i}',str(p)],check=True)
        samples=[sf.read(p,dtype='float32')[0] for p in paths]
        assert all(np.array_equal(samples[0], x) for x in samples[1:])
        assert len({p.read_bytes() for p in paths})==3
        vad.runtime_identity=lambda: ['benchmark-simulated-model']
        speaker.version=lambda _: 'benchmark-simulated-model'
        for name in ('embedding.onnx','segmentation.onnx'):
            (root/name).write_bytes(b'benchmark-model')
        calls=[]; speaker_calls=0
        def scan(*args):
            calls.append(1)
            return [(100,47000)],48000
        expected=[[0,2500,'Speaker 1',None]]
        for p in paths:
            assert vad.scan_cached(scan,p,{},checkpoint_dir=root/'vad')==([(100,47000)],48000)
            ident=speaker.identity(p,root,0)
            assert ident
            rows=speaker.load(root/'speaker',ident,0)
            if rows is None:
                speaker_calls+=1
                speaker.save(root/'speaker',ident,0,expected)
                rows=expected
            assert rows==expected
        print(json.dumps(dict(version=__version__,files=3,seconds=3,actual_pcm_equal=True,vad_scan_calls=len(calls),speaker_cache_misses=speaker_calls,model_inference='simulated'),indent=2))

if __name__=='__main__':
    main()
