import numpy as np
from vnvoice.speaker_refinement import merge_similar, refine, sample_regions


def turns():
    return [[0,2000,'Speaker 1',None],[2200,4200,'Speaker 2',None],
            [4400,6400,'Speaker 1',None],[6600,8600,'Speaker 2',None]]


def test_merge_and_preserve_timing():
    t=turns(); r,n=merge_similar(t,{'Speaker 1':[[1,0],[1,.01]],'Speaker 2':[[1,.02],[1,.03]]})
    assert n==1 and len({x[2] for x in r})==1
    assert [x[:2] for x in r]==[x[:2] for x in t]


def test_overlap_prevents_merge():
    t=turns(); t[1][0]=1000
    r,n=merge_similar(t,{k:[[1,0],[1,0]] for k in ['Speaker 1','Speaker 2']})
    assert n==0
    assert len(sample_regions(t,16000,160000))==0


def test_heterogeneous_or_missing_evidence():
    for x in ([[1,0],[0,1]], [[1,0]], [[0,0],[0,0]]):
        assert merge_similar(turns(),{'Speaker 1':x,'Speaker 2':[[1,0],[1,0]]})[1]==0


def test_no_transitive_chain():
    t=[[0,1,'A'],[2,3,'B'],[4,5,'C']]
    v=lambda angle: [[np.cos(angle),np.sin(angle)]]*2
    assert merge_similar(t,{'A':v(0),'B':v(.35),'C':v(.7)})[1]==1


def test_refinement_sample_budget_and_silence():
    t=turns(); calls=[]
    def extract(x): calls.append(len(x)); return [1,0]
    assert refine(t,np.linspace(.08,.18,160000,dtype=np.float32),16000,extract)[1]==1
    assert len(calls)==4
    calls.clear()
    assert refine(t,np.zeros(160000,dtype=np.float32),16000,extract)[1]==0
    assert not calls


def test_filter_opt_in(monkeypatch):
    import pytest
    from vnvoice.speech_preprocessing import speech_filter_args
    monkeypatch.delenv('VNVOICE_SPEECH_FILTER',raising=False)
    assert speech_filter_args()==[]
    monkeypatch.setenv('VNVOICE_SPEECH_FILTER','bandpass')
    assert speech_filter_args()==['-af','highpass=f=70,lowpass=f=6000']
    monkeypatch.setenv('VNVOICE_SPEECH_FILTER','bad')
    with pytest.raises(ValueError): speech_filter_args()


def test_real_filter_decode(tmp_path,monkeypatch):
    import shutil, subprocess, pytest
    from vnvoice.voice_classifier import analyze_cues
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg missing')
    p=tmp_path/'audio.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=200:duration=2',str(p)],check=True)
    monkeypatch.setenv('VNVOICE_SPEECH_FILTER','bandpass')
    assert analyze_cues(p,[(0,1500)],classifier=lambda x: np.array([.95,.05]))[0][0]=='Nam (ước lượng)'
