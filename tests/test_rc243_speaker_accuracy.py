import numpy as np
from vnvoice.speaker_refinement import split_mixed_clusters
from vnvoice import voice_classifier as vc


def fixture():
    rate=16000
    turns=[[i*2000,(i+1)*2000,'Speaker 1',None] for i in range(4)]
    audio=np.repeat(np.array([.1,.2,.11,.21],dtype=np.float32),2*rate)
    return turns,audio,rate


def test_split_requires_two_independent_groups_and_preserves_time():
    turns,audio,rate=fixture()
    out,n=split_mixed_clusters(turns,audio,rate,lambda x:[1,0] if x.mean()<.15 else [0,1])
    assert n==1
    assert out[0][2]==out[2][2]!=out[1][2]==out[3][2]
    assert [t[:2] for t in out]==[t[:2] for t in turns]
    assert all(t[2]=='Speaker 1' for t in turns)


def test_no_split_single_voice_or_missing_samples():
    turns,audio,rate=fixture()
    for extract in (lambda x:[1,0],lambda x:None,lambda x:[float('nan'),0]):
        assert split_mixed_clusters(turns,audio,rate,extract)==(turns,0)
    assert split_mixed_clusters(turns,audio,rate,lambda x:[1,0],budget=3)==(turns,0)


def test_no_split_overlaps_and_short_turns():
    turns,audio,rate=fixture()
    turns.append([500,1500,'Speaker 2',None])
    assert split_mixed_clusters(turns,audio,rate,lambda x:[1,0])==(turns,0)
    turns.pop(); turns[0][1]=700
    assert split_mixed_clusters(turns,audio,rate,lambda x:[1,0])==(turns,0)


def test_explicit_variant_independent_of_environment(monkeypatch,tmp_path):
    import importlib.metadata
    monkeypatch.setenv('VNVOICE_VOICE_CLASSIFIER_VARIANT','v1')
    monkeypatch.setattr(importlib.metadata,'version',lambda name:'test')
    pcm=tmp_path/'x.pcm';pcm.write_bytes(b'test')
    assert vc._region_identity(pcm,None,'v2')[1]==vc.V2_SHA256
    assert vc._region_identity(pcm,None,'v1')[1]==vc.SHA256


def test_explicit_variant_passed_to_classifier(tmp_path,monkeypatch):
    import shutil,subprocess,pytest
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    p=tmp_path/'x.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=2',str(p)],check=True)
    seen=[]
    def classifier(variant=None):
        seen.append(variant);return lambda x:np.array([.96,.04])
    monkeypatch.setattr(vc,'Classifier',classifier)
    result=vc.analyze_cues(p,[(0,1500)],variant='v2',gate=lambda x:[(0,len(x))])
    assert seen==['v2'] and result[0][0]==vc.LABELS[0]


def test_retry_uses_selected_regions_and_keeps_global_speaker_evidence():
    import ast
    from pathlib import Path
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text()
    tree=ast.parse(source)
    fn=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_video_diarize_done')
    segment=ast.get_source_segment(source,fn)
    assert 'selected_regions' in segment and 'selected_assessments' in segment
    assert 'self.enqueue(analyze_cues, source, selected_regions' in segment
