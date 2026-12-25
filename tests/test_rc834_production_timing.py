import json
from vnvoice.video_tools import Cue
from vnvoice.media_integrity import source_signature
from vnvoice.production_timing import capture, production_preflight


def test_evidence_resume_and_translation(tmp_path):
    source=tmp_path/'video'; source.write_bytes(b'video')
    cues=[Cue(0,500,'hello')]
    coverage={'schema':1,'sample_rate':16000,'mode':'adaptive','duration_seconds':1,'speech_spans':[(0,16000)],'timecode_intelligence':{'final_timing_audit':{'status':'completed','tail_candidates':1}}}
    path=tmp_path/'evidence.json'
    path.write_text(json.dumps(capture(cues,source,source_signature(source),coverage)))
    report=production_preflight([Cue(0,500,'xin chao')],source,1000,path)
    assert report['evidence_matches'] and not report['errors']
    assert any('0.50' in w for w in report['warnings'])
    assert any('biên cuối' in w for w in report['warnings'])
    assert not production_preflight([Cue(0,600,'hello')],source,1000,path)['evidence_matches']
    source.write_bytes(b'changed')
    assert not production_preflight(cues,source,1000,path)['evidence_matches']


def test_missing_or_corrupt_evidence_never_means_verified(tmp_path):
    source=tmp_path/'video'; source.touch(); path=tmp_path/'missing'
    for content in [None,'{bad','null','[]']:
        if content is not None: path.write_text(content)
        r=production_preflight([Cue(0,1200,'x')],source,1000,path)
        assert not r['evidence_matches'] and r['errors'] and r['warnings']


def test_batch_checks_before_removal_and_tts():
    from pathlib import Path
    s=(Path(__file__).resolve().parents[1]/'src/vnvoice/autonomous.py').read_text()
    assert s.index('timing_check = production_preflight') < s.index("if config.remove: stage('Xóa phụ đề'") < s.index("if config.dub: stage('Lồng tiếng'")
    assert 'coverage_out=coverage' in s


def test_structurally_corrupt_diagnostics(tmp_path):
    source=tmp_path/'video'; source.touch(); path=tmp_path/'evidence.json'
    cues=[Cue(0,500,'hello')]
    data=capture(cues,source,source_signature(source),{'anything':1})
    data['diagnostics']={'recall_audit':{'unresolved_count':'broken'}}
    path.write_text(json.dumps(data))
    report=production_preflight(cues,source,1000,path)
    assert not report['evidence_matches'] and report['warnings'] and not report['errors']
