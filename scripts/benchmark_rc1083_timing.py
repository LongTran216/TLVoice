"""Compare RC1082 source closure to RC1083 on fixture PCM and reference geometry."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def probe(root):
    from vnvoice import __version__
    from vnvoice.video_tools import Cue,parse_srt
    from vnvoice.final_timing_audit import audit_final_timing
    from vnvoice.recognition_quality_controller import final_quality
    from vnvoice.speech_workspace import build_speech_map
    from vnvoice.media_integrity import source_signature
    from vnvoice.completion_guidance import attach_guidance,current_guidance,review_ranges
    p=root/'tests/media/rc52'; wav=p/'narration.wav'
    refs=parse_srt((p/'reference.srt').read_text(encoding='utf-8-sig'))
    spans=[(c.start_ms*16,c.end_ms*16) for c in refs]
    coverage=dict(schema=1,sample_rate=16000,mode='speech_first',duration_seconds=12,speech_spans=spans)
    cues=[Cue(150,1250,'Wait here.'),*refs[1:]]
    before=[(c.start_ms,c.end_ms,c.text) for c in cues]
    report=audit_final_timing(cues,wav,spans)
    q=final_quality(cues,dict(coverage,timecode_intelligence={'final_timing_audit':report}))
    stamp=build_speech_map(coverage,wav,source_signature(wav))
    g=current_guidance(attach_guidance(stamp,cues,q),cues)
    windows=review_ranges({'recognition_guidance':g})
    suspect=[*refs,Cue(4000,5000,'unverified')]
    full=final_quality(suspect,coverage)
    partial=final_quality(suspect,dict(coverage,mode='gap_scan'))
    stale=final_quality(list(reversed(cues)),dict(coverage,timecode_intelligence={'final_timing_audit':report}))
    return dict(version=__version__,edge_counts=[report['onset_candidates'],report['tail_candidates']],
        reviewed=windows,unchanged=before==[(c.start_ms,c.end_ms,c.text) for c in cues],
        full_suspects=full.get('cue_activity',{}).get('no_activity',0),
        partial_suspects=partial.get('cue_activity',{}).get('no_activity',0),
        stale=stale.get('boundary_evidence','legacy'),invalid_map=final_quality(refs,dict(coverage,speech_spans=[(0,192001)]))['map_state'],
        uncovered=final_quality(refs[::2],coverage)['all_residual']['samples'])
def compare(baseline,candidate,candidate_version="18.0.265rc1083"):
    def child(root):
        env=dict(os.environ,PYTHONPATH=str(root/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
        return json.loads(subprocess.check_output([sys.executable,str(Path(__file__).resolve()),'--probe',str(root)],cwd=root,env=env,timeout=60))
    b,c=child(baseline),child(candidate)
    gates=dict(version=b['version']=='18.0.264rc1082' and c['version']==candidate_version,
        edge_detection_parity=b['edge_counts']==c['edge_counts']==[1,1],
        exact_review_windows=not b['reviewed'] and [(r[0],r[1]) for r in c['reviewed']]==[(150,500),(150,1250),(1000,1250)],
        no_mutation=b['unchanged'] and c['unchanged'],
        silent_cue_suspect=b['full_suspects']==0 and c['full_suspects']==1,
        partial_not_negative=c['partial_suspects']==0,
        stale_blocked=c['stale']=='stale',
        malformed_map_rejected=b['invalid_map']=='available' and c['invalid_map']=='invalid',
        recall_geometry_parity=b['uncovered']==c['uncovered']==991*16)
    return dict(scope='Actual fixture PCM plus reference-derived speech regions, not model inference or WER.',baseline=b,candidate=c,gates=gates,passed=all(gates.values()))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--probe',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.probe:print(json.dumps(probe(a.probe.resolve()),ensure_ascii=True))
    else:
        r=compare(a.baseline.resolve(),ROOT);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');print(r['gates']);sys.exit(0 if r['passed'] else 1)
