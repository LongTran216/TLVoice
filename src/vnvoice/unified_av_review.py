"""Project-local, read-only joint acoustic/visual diagnostics. No label writeback."""
import argparse
from collections import Counter
import json
from pathlib import Path
from .media_integrity import source_signature, ensure_distinct_audio_target
from .visual_identity_review import review_identity
from .visual_face_review import review as face_review, Reader
from .speaker_acoustic_workspace import review_project_audio


def combine(audio, acoustic, face):
    if not audio.get('source') or any(r.get('source') != audio['source'] for r in (acoustic, face)):
        raise ValueError('Source mismatch')
    from .speaker_evidence_guard import unique_rows, independent_rows, trusted_anchors
    rows=unique_rows(audio)
    ac=acoustic['acoustic']; identities=trusted_anchors(rows, acoustic['anchors'], ac)
    known=set(identities.values())
    reserved={a['row'] for a in acoustic['anchors']}
    duplicates={i for group in ac.get('duplicate_pcm_groups',[]) for i in group}
    clean=independent_rows(rows)
    counts=Counter(r['row'] for r in acoustic['rows'])
    for r in acoustic['rows']:
        i=r['row']
        if (type(i) is int and i in clean and i not in reserved and i not in duplicates
                and counts[i]==1 and not rows[i]['locked']
                and r.get('previous_label', rows[i]['label'])==rows[i]['label']
                and r.get('proposed_identity') in known and r['status'] in ('label_agrees','label_conflict_review')):
            identities[i]=r['proposed_identity']
    pairs=[]; seen=set()
    for p in face['comparisons']:
        i,j=p['rows']; a,b=rows[i],rows[j]; key=tuple(sorted((i,j)))
        if i==j or key in seen or p['labels']!=[a['label'],b['label']]:
            raise ValueError('Stale or duplicate face comparison')
        seen.add(key)
        visual=p['relation']
        if visual not in ('same','different','uncertain'): raise ValueError('Invalid visual relation')
        # Overlap prevents independent identity corroboration.
        voice='unknown'
        if i in identities and j in identities and (a['end_ms']<=b['start_ms'] or b['end_ms']<=a['start_ms']):
            voice='same' if identities[i]==identities[j] else 'different'
        if voice=='unknown' or visual=='uncertain': status='single_modality_or_uncertain'
        elif voice!=visual: status='modality_conflict'
        elif voice=='same' and a['label']!=b['label']: status='joint_split_candidate'
        elif voice=='different' and a['label']==b['label']: status='joint_merge_candidate'
        else: status='joint_consistency'
        pairs.append(dict(rows=[i,j],labels=p['labels'],voice=voice,visual=visual,status=status,locked=a['locked'] or b['locked']))
    return dict(schema=1,source=audio['source'],scope='manual review only; uncalibrated evidence',counts=dict(Counter(p['status'] for p in pairs)),pairs=pairs,acoustic_label_audit=acoustic['label_audit'],audio_only_rows=[r['row'] for r in acoustic['rows'] if not r['visual_links']], acoustic=acoustic,face=face)


def run(audio, visual, selections, run_acoustic, read_face, *, budget=64, limit=24):
    acoustic=review_identity(audio,visual,selections,run_acoustic,budget=budget)
    face=face_review(audio,visual,read_face,limit=limit)
    return combine(audio,acoustic,face)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('video','audio_report','visual_report','anchors','output'): p.add_argument(name)
    p.add_argument('--root',default='.'); p.add_argument('--budget',type=int,default=64); p.add_argument('--limit',type=int,default=24)
    a=p.parse_args(); sig=source_signature(a.video)
    for path in (a.video,a.audio_report,a.visual_report,a.anchors): ensure_distinct_audio_target(path,a.output)
    if Path(a.output).exists(): raise FileExistsError(a.output)
    audio,visual,manifest=[json.loads(Path(path).read_text(encoding='utf-8-sig')) for path in (a.audio_report,a.visual_report,a.anchors)]
    if any(x.get('source')!=list(sig) for x in (audio,visual,manifest)): raise ValueError('Source mismatch')
    by_id={r['row']:r for r in audio['rows']}
    for anchor in manifest['anchors']:
        r=by_id[anchor['row']]
        if any(anchor[k]!=r[k] for k in ('text','start_ms','end_ms')): raise ValueError('Stale anchor')
    selections=[(r['row'],r['identity']) for r in manifest['anchors']]
    from .visual_model_setup import paths,valid_yunet,sface_path,valid_sface
    yunet=paths(a.root)[0]; sface=sface_path(a.root)
    if not valid_yunet(yunet) or not valid_sface(sface): raise ValueError('Run INSTALL_VISUAL_SPEAKER.bat --sface')
    # Sequential phases: do not hold the SFace reader during acoustic inference.
    ac=review_identity(audio,visual,selections,lambda *args,**kw:review_project_audio(a.video,sig,*args,**kw),budget=a.budget)
    reader=Reader(a.video,yunet,sface)
    try: face=face_review(audio,visual,reader,limit=a.limit)
    finally: reader.close()
    result=combine(audio,ac,face)
    if source_signature(a.video)!=sig: raise ValueError('Source changed')
    with Path(a.output).open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)

if __name__=='__main__': main()
