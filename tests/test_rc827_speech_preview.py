import ast
from pathlib import Path
from threading import Event
from types import SimpleNamespace as S
import wave
import numpy as np
import pytest
from vnvoice.video_tools import Cue
from vnvoice.speech_boundary_precision import refine_boundaries
from vnvoice.precision_asr import word_bounds, split_word_segments
from vnvoice.video_session_recovery import save_snapshot, load_snapshot


def pcm(tmp_path, quiet=False):
    p=tmp_path/'source.wav'
    data=np.zeros(32000,dtype='<i2'); data[8000:19200]=np.resize(np.array([1800,-1800],dtype=np.int16),len(data[8000:19200]))
    if quiet: data[4800]=1
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(data.tobytes())
    return p


def test_both_boundaries(tmp_path):
    cue=Cue(250,1050,'xin chào',speaker='A')
    rows,report=refine_boundaries([cue],pcm(tmp_path),[(8000,19200)])
    # Both edges are refined with one bounded PCM pass.
    assert rows[0].start_ms==500
    assert rows[0].text==cue.text and rows[0].speaker=='A'
    assert report['onset_adjusted']==1 and rows[0].end_ms==1200
    rows,report=refine_boundaries([Cue(500,1050,'xin chào')],pcm(tmp_path),[(8000,19200)])
    assert rows[0].end_ms==1200 and report['tail_extended']==1


def test_weak_onset_preserved(tmp_path):
    cue=Cue(250,1050,'xin chào')
    rows,_=refine_boundaries([cue],pcm(tmp_path,True),[])
    assert rows==[cue]


def test_large_tail_remains_unresolved(tmp_path):
    cue=Cue(500,900,'xin chào')
    rows,r=refine_boundaries([cue],pcm(tmp_path),[(8000,19200)])
    assert rows==[cue] and r['unresolved_tail_count']==1


def test_adjacent_speaker_protected(tmp_path):
    cues=[Cue(500,1050,'xin chào'),Cue(1100,1300,'tôi đây')]
    rows,r=refine_boundaries(cues,pcm(tmp_path),[(8000,19200)])
    assert rows==cues and r['tail_extended']==0


def test_silent_tail_not_extended(tmp_path):
    cues=[Cue(500,1200,'xin chào')]
    rows,r=refine_boundaries(cues,pcm(tmp_path),[(8000,20800)])
    assert rows==cues and r['unresolved_tail_count']==1


def test_cancel(tmp_path):
    e=Event();e.set()
    with pytest.raises(InterruptedError): refine_boundaries([Cue(250,1050,'a')],pcm(tmp_path),[],cancel=e)


def test_overlapping_words_cannot_shorten_segment():
    row=S(start=0,end=2,text='a b',words=[S(start=.2,end=1.2,word='a'),S(start=1,end=1.8,word=' b')])
    assert word_bounds(row)==(0,2)
    assert list(split_word_segments([row]))==[row]


def test_frame_session_roundtrip(tmp_path):
    data=dict(schema=1,video='a.mp4',output_frame=(1080,1920),frame_fit='blur',caption_font_size=43)
    p=tmp_path/'session.json'; save_snapshot(p,data)
    restored,_=load_snapshot(p)
    assert restored['output_frame']==[1080,1920] and restored['frame_fit']=='blur' and restored['caption_font_size']==43
    with pytest.raises(ValueError): save_snapshot(p,dict(data,output_frame=[10,10]))


def test_gui_source_wiring():
    src=Path(__file__).parents[1]/'src/vnvoice'
    main=(src/'main.py').read_text(); dialog=(src/'frame_preview_dialog.py').read_text()
    assert 'layout.addWidget(export_toggle)' in main and 'export_panel_open' in main
    assert '_WorkspaceColumns(frame_group, output_group, compact=True)' in main
    assert 'on_applied=self._video_sync_output_preview' in main
    assert 'on_applied()' in dialog and 'control.blockSignals(True)' in dialog
    assert 'self._blur_backdrop.configure(self._output_target, fit, width, height)' in main
    for f in ['main.py','frame_preview_dialog.py','live_frame_blur.py','live_frame_widget.py','long_video_workspace.py']:
        ast.parse((src/f).read_text())


def test_caption_preview_scale():
    from vnvoice.frame_preview_geometry import caption_preview_scale
    assert caption_preview_scale(192,108)==.1
    assert caption_preview_scale(180,320,portrait_output=True)==pytest.approx(320/1080)
    assert caption_preview_scale(180,320)==pytest.approx(180/1920)


def test_report_keeps_unresolved_tail_visible():
    from vnvoice.recognition_report import recognition_diagnostics, diagnostic_issues
    d=recognition_diagnostics({'timecode_intelligence':{'speech_boundary_precision':{'onset_adjusted':2,'tail_extended':1,'tail_extension_ms':150,'unresolved_tail_count':3}}})
    flags=diagnostic_issues(d)
    assert any(severity=='warning' and '3' in msg for _,severity,msg in flags)
    assert d['speech_boundary_precision']['tail_extension_ms']==150


def test_tail_with_silent_break_not_extended(tmp_path):
    p=pcm(tmp_path)
    with wave.open(str(p),'rb') as f:
        x=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').copy()
    x[17760:18400]=0
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE','')); f.writeframes(x.tobytes())
    cue=Cue(500,1050,'a')
    out,r=refine_boundaries([cue],p,[(8000,19200)])
    assert out==[cue] and r['unresolved_tail_count']==1
