"""RC835: original ASR segment edges support bounded PCM/VAD verification."""
from types import SimpleNamespace as S
import wave
import numpy as np
import pytest
from vnvoice.precision_asr import split_word_segments
from vnvoice.semantic_speech import reconstruct
from vnvoice.subtitle_ai import clean_transcription_segments, refine_cues_with_audio
from vnvoice.video_tools import Cue


def wav(tmp_path, gap=False):
    p=tmp_path/'source.wav'
    x=np.zeros(48000,dtype='<i2'); x[8000:24000]=np.resize(np.array([1800,-1800],dtype=np.int16),len(x[8000:24000]))
    if gap: x[20480:21120]=0
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    return p


def segment(text='xin chào'):
    return S(start=.5,end=1.5,text=text,words=[S(start=.75,end=1.0,word='xin'),S(start=1.0,end=1.25,word=' chào')],avg_logprob=-.2,no_speech_prob=.01)


def test_supported_both_edges(tmp_path):
    edges={}; rows=clean_transcription_segments(list(split_word_segments([segment()])),3,source_edges=edges)
    assert edges=={0:(500,1500)} and rows==[Cue(750,1250,'xin chào')]
    p=wav(tmp_path); spans=[(8000,24000)]; r={}
    assert refine_cues_with_audio(rows,p,speech_spans=spans)==rows
    out=refine_cues_with_audio(rows,p,speech_spans=spans,source_edges=edges,report=r)
    assert out==[Cue(500,1500,'xin chào')]
    assert r['source_supported_head']==r['source_supported_tail']==1


def test_no_vad_no_extension(tmp_path):
    rows=[Cue(750,1250,'xin chào')]
    assert refine_cues_with_audio(rows,wav(tmp_path),source_edges={0:(500,1500)})==rows


def test_continuity_required(tmp_path):
    rows=[Cue(750,1250,'xin chào')]
    out=refine_cues_with_audio(rows,wav(tmp_path,True),speech_spans=[(8000,24000)],source_edges={0:(500,1500)})
    assert out[0].end_ms==1250


def test_neighbour_protected(tmp_path):
    rows=[Cue(750,1250,'xin chào'),Cue(1300,1600,'khác')]
    out=refine_cues_with_audio(rows,wav(tmp_path),speech_spans=[(8000,24000)],source_edges={0:(500,1500)})
    assert out==rows


def test_cap_320ms(tmp_path):
    rows=[Cue(850,1100,'xin chào')]
    out=refine_cues_with_audio(rows,wav(tmp_path),speech_spans=[(8000,24000)],source_edges={0:(0,3000)})
    assert out==rows


def test_fast_unchanged(tmp_path):
    rows=[Cue(750,1250,'xin chào')]
    assert refine_cues_with_audio(rows,wav(tmp_path),'fast',speech_spans=[(8000,24000)],source_edges={0:(500,1500)})==rows


def test_outer_edges_only():
    row=S(start=.2,end=3.,text='hello! world',words=[S(start=.5,end=1.3,word='hello!'),S(start=1.4,end=2.7,word=' world')])
    for result in [list(split_word_segments([row])),reconstruct([row])[0]]:
        edges={}; cues=clean_transcription_segments(result,3,source_edges=edges)
        assert len(cues)==2
        assert edges=={0:(200,1300),1:(1400,3000)}


def test_nested_merge_drops_ambiguous_evidence():
    edges={}; rows=clean_transcription_segments([S(start=0,end=2,text='a'),S(start=.5,end=1,text='b')],3,source_edges=edges)
    assert len(rows)==1 and edges=={}
