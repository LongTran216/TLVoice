from vnvoice.video_tools import Cue
from vnvoice.pre_dub_timing import preflight, make_stamp
from vnvoice.media_integrity import source_signature


def test_invalid_and_overlap():
    r=preflight([Cue(0,1000,'a'),Cue(500,800,'b'),Cue(1100,1000,'c')],'',1000)
    assert len(r['errors'])==1 and len(r['warnings'])==1


def test_current_audit_and_gap(tmp_path):
    p=tmp_path/'source'; p.write_bytes(b'a'); sig=source_signature(p)
    cues=[Cue(0,500,'a')]
    stamp=make_stamp(cues,p,sig,{'final_timing_audit':{'status':'completed','onset_candidates':1}})
    sm=dict(schema=1,signature=list(sig),mode='balanced',duration_ms=1000,spans_ms=[(0,1000)])
    r=preflight(cues,p,1000,speech_map=sm,audit_stamp=stamp)
    assert len(r['warnings'])==2 and '0.50' in r['warnings'][0]
    assert 'biên đầu' in r['warnings'][1]
    assert cues[0].end_ms==500


def test_stale_timing_and_source(tmp_path):
    p=tmp_path/'source'; p.write_bytes(b'a'); sig=source_signature(p)
    cues=[Cue(0,500,'a')]; stamp=make_stamp(cues,p,sig,{'final_timing_audit':{'status':'completed','onset_candidates':1}})
    for rows in [[Cue(0,600,'a')],cues]:
        if rows==cues: p.write_bytes(b'changed')
        r=preflight(rows,p,1000,audit_stamp=stamp)
        assert any('khớp timecode' in w for w in r['warnings'])
        assert not any('biên đầu còn nghi vấn' in w for w in r['warnings'])


def test_translation_and_reordering_keep_acoustic_stamp(tmp_path):
    p=tmp_path/'source'; p.write_bytes(b'a'); sig=source_signature(p)
    cues=[Cue(0,500,'a'),Cue(500,1000,'b')]
    stamp=make_stamp(cues,p,sig,{'final_timing_audit':{'status':'completed','tail_candidates':1}})
    r=preflight([Cue(500,1000,'translated'),Cue(0,500,'translated')],p,1000,audit_stamp=stamp)
    assert any('biên cuối' in w for w in r['warnings'])


def test_gui_preflight_before_confirmation_and_worker():
    import ast
    from pathlib import Path
    source=(Path(__file__).resolve().parents[1]/'src/vnvoice/main.py').read_text(encoding='utf-8')
    method=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='_video_generate_dubbing')
    code=ast.get_source_segment(source,method)
    assert code.index('probe_media_duration_ms(source_path)') < code.index('timing_check = preflight') < code.index('QMessageBox.question') < code.index('self.video_dub_btn.setEnabled(False)')
    assert 'timing_audit_matches=False' in source
