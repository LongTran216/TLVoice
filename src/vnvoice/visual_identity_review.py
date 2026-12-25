"""Read-only cross-scene acoustic review of local AV associations.
No face recognition, automatic anchor selection, or label writeback.
"""
import argparse
import json
from pathlib import Path
from collections import defaultdict
from .visual_speaker_fusion import fuse
from .speaker_acoustic_workspace import build_anchors, review_project_audio
from .media_integrity import source_signature, ensure_distinct_audio_target


def review_identity(audio, visual, selections, run_acoustic, *, budget=64):
    fusion = fuse(audio, visual)
    anchors = build_anchors(audio, selections)
    reserved = {a['row'] for a in anchors}
    rows = {r['row']: r for r in audio['rows']}
    by_row = defaultdict(list)
    for item in fusion['results']:
        if item['row'] is not None:
            by_row[item['row']].append(item)
    from .character_identity_audit import balanced_targets, audit_labels
    from .speaker_risk_plan import risk_flags
    flags = risk_flags(audio)
    priority = {i for i, r in rows.items()
                if (r['start_ms'], r['end_ms']) in flags}
    targets = balanced_targets(rows, by_row, reserved, priority=priority)
    result = run_acoustic(audio, {'suggestions': [], 'reviewed_source': []}, anchors,
                          selected_rows=targets, budget=budget)
    # Conflicting or repeated verdicts must not silently become last-wins.
    verdicts = {}
    repeated = set()
    for verdict in result['results']:
        i = verdict['row']
        if i in verdicts:
            repeated.add(i)
        verdicts[i] = verdict
    for i in repeated:
        verdicts[i] = {'status': 'duplicate_acoustic_verdict'}
    known = {a['identity'] for a in anchors}
    profiles = defaultdict(list)
    output = []
    for i in targets:
        r = rows[i]; v = verdicts.get(i, {})
        identity = v.get('identity') if v.get('status')=='proposed_for_manual_approval' and v.get('identity') in known else None
        links = [dict(start_ms=x['start_ms'], end_ms=x['end_ms'], tracklet=x['tracklet'])
                 for x in by_row[i] if x['status']=='experimental_association']
        status = 'insufficient_acoustic_evidence'
        if identity:
            status = ('label_agrees' if identity == r['label'] else 'label_conflict_review')
            profiles[identity].append(dict(row=i, visual_links=links))
        output.append(dict(row=i, previous_label=r['label'], proposed_identity=identity,
                           status=status, visual_links=links, acoustic_status=v.get('status','not_checked')))
    return dict(schema=1, source=audio['source'], scope='manual review only; scene-local tracklets, no face reidentification',
                anchors=anchors, rows=output, profiles=dict(profiles), acoustic=result,
                priority_rows=[i for i in targets if i in priority],
                label_audit=audit_labels(rows, anchors, output, result))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('video','audio_report','visual_report','anchors','output'): p.add_argument(name)
    p.add_argument('--budget',type=int,default=64)
    a=p.parse_args(); sig=source_signature(a.video)
    for path in (a.video,a.audio_report,a.visual_report,a.anchors): ensure_distinct_audio_target(path,a.output)
    audio,visual,manifest=[json.loads(Path(path).read_text(encoding='utf-8-sig')) for path in (a.audio_report,a.visual_report,a.anchors)]
    if audio.get('source')!=list(sig) or manifest.get('source')!=list(sig): raise ValueError('Source mismatch')
    # Exact cue snapshot prevents stale manual anchors after edits.
    by_id={r['row']:r for r in audio['rows']}
    for anchor in manifest['anchors']:
        r=by_id[anchor['row']]
        if any(anchor[k]!=r[k] for k in ('text','start_ms','end_ms')): raise ValueError('Stale anchor')
    selections=[(r['row'],r['identity']) for r in manifest['anchors']]
    def run(*args,**kw): return review_project_audio(a.video,sig,*args,**kw)
    result=review_identity(audio,visual,selections,run,budget=a.budget)
    if source_signature(a.video)!=sig: raise ValueError('Source changed')
    with Path(a.output).open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)

if __name__=='__main__': main()
