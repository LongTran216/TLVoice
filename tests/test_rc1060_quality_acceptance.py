import hashlib
import json
import pytest
from vnvoice.quality_acceptance import evaluate, main
from vnvoice.speaker_acceptance import diarization_error
from vnvoice.acceptance_metrics import score


def cue(text='xin chào', a=0, b=1000, speaker='A'):
    return dict(start_ms=a, end_ms=b, text=text, speaker=speaker)


def pair(r, p):
    return dict(reference=r, prediction=p)


@pytest.mark.parametrize('a,b', [('-5','5'), ('1.5','15'), ('1.5%','1.5'), ('không ăn','khôngăn'), ('now here','nowhere')])
def test_legacy_zero_but_strict_nonzero(a,b):
    result = evaluate([pair(cue(a),cue(b))])
    assert result['cer_including_unpaired'] == 0
    assert result['strict_content_including_unpaired']['edits'] > 0


def test_strict_nfc_and_whitespace():
    r = evaluate([pair(cue('café  xin'),cue('cafe\u0301\txin'))])
    assert r['strict_content_including_unpaired']['cer'] == 0


def test_unpaired_strict_counts():
    r = evaluate([pair(cue('-5'),None), pair(None,cue('2%'))])
    assert r['strict_content_including_unpaired']['reference_chars'] == 2
    assert r['strict_content_including_unpaired']['edits'] == 4
    assert r['strict_content_including_unpaired']['cer'] == 2


def test_missing_speaker_and_disjoint():
    r = evaluate([pair(cue(),cue()), pair(cue(a=2000,b=3000),None),
                  pair(cue(a=4000,b=5000),cue(a=5000,b=6000)),
                  pair(cue(a=6000,b=7000),cue(a=6000,b=7000,speaker=None))])
    assert r['paired_metrics']['speaker_label_accuracy'] == pytest.approx(2/3)
    assert r['speaker_including_missed'] == dict(labeled=4, correct_overlapping=1,
        incorrect_or_disjoint=1, unknown_overlapping=1, missing_prediction=1, accuracy=.25)
    assert r['paired_boundaries']['disjoint_pairs'] == 1


def test_union_coverage_counts_overlap_once():
    r = evaluate([pair(cue(a=0,b=1000),cue(a=200,b=800)),
                  pair(cue(a=500,b=1500),None), pair(None,cue(a=2000,b=2500))])
    assert r['time_coverage']['reference_ms'] == 1500
    assert r['time_coverage']['overlap_ms'] == 600
    assert r['time_coverage']['missed_ms'] == 900
    assert r['time_coverage']['extra_ms'] == 500
    assert r['cue_coverage']['uncovered_prediction_cues'] == 1
    assert r['paired_boundaries']['max_late_start_ms'] == 200
    assert r['paired_boundaries']['max_early_end_ms'] == 200


def test_all_extra_is_not_zero_error():
    r = evaluate([pair(None,cue('abc'))])
    assert r['cer_including_unpaired'] is None
    assert r['strict_content_including_unpaired']['cer'] is None
    assert r['legacy_content_counts']['edits'] == 3
    assert r['time_coverage']['extra_ms'] == 1000
    assert r['speaker_including_missed']['accuracy'] is None


@pytest.mark.parametrize('bad', [True, '100', float('inf'), float('nan'), -1])
def test_invalid_der_time(bad):
    with pytest.raises(ValueError):
        diarization_error([cue(b=bad)], [])


@pytest.mark.parametrize('bad', [dict(text=123),dict(speaker=True),dict(start_ms=False)])
def test_invalid_cues(bad):
    for fn in (evaluate,score):
        with pytest.raises(ValueError): fn([pair(cue()|bad,cue())])


def test_require_explicit_pair_fields():
    with pytest.raises(ValueError): evaluate([{'reference':cue()}])


def test_report_hash_and_no_certification(tmp_path,capsys):
    source=tmp_path/'input.json'; source.write_text(json.dumps([pair(cue(),cue())]), encoding='utf-8')
    out=tmp_path/'report.json'
    assert main([str(source),'--output',str(out)]) == 0
    result=json.loads(out.read_text(encoding='utf-8'))
    assert result['report_provenance']['input_sha256'] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert result['report_provenance']['release_certified'] is False
    assert json.loads(capsys.readouterr().out)==result


def test_no_overwrite_input(tmp_path):
    source=tmp_path/'input.json'; source.write_text('[]')
    with pytest.raises(SystemExit): main([str(source),'--output',str(source)])
    assert source.read_text()=='[]'


def test_atomic_report_failure_preserves_previous(tmp_path,monkeypatch):
    import vnvoice.atomic_storage as storage
    source=tmp_path/'input.json'; source.write_text(json.dumps([pair(cue(),cue())]),encoding='utf-8')
    out=tmp_path/'report.json'; out.write_text('previous')
    def fail(*a,**k): raise OSError('injected replace failure')
    monkeypatch.setattr(storage.os,'replace',fail)
    with pytest.raises(OSError): main([str(source),'--output',str(out)])
    assert out.read_text()=='previous'
    assert not list(tmp_path.glob('.vnvoice-*.tmp'))
