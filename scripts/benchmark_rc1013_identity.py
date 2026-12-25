"""Synthetic policy benchmark; no real audio, vision model or DER claims."""
import json
from copy import deepcopy
from vnvoice.unified_av_resolution import proposals
from vnvoice.unified_av_review import combine


def fixture():
    rows=[dict(row=i+1,label=n,text='line',start_ms=i*2000,end_ms=i*2000+1600,locked=False) for i,n in enumerate(['A','B','C'])]
    report=dict(source=['video'],rows=rows)
    ac=dict(source=['video'],anchors=[dict(row=1,identity='A')],rows=[dict(row=2,previous_label='B',proposed_identity='A',status='label_conflict_review',visual_links=[])],label_audit={},acoustic=dict(reference_banks_complete=True,duplicate_pcm_groups=[],valid_reference_rows=[1]))
    result=dict(source=['video'],acoustic=ac,pairs=[dict(rows=[1,2],labels=['A','B'],status='joint_split_candidate',voice='same',visual='same')])
    face=dict(source=['video'],comparisons=[dict(rows=[1,2],labels=['A','B'],relation='same')])
    return report,result,face


def run():
    out={}
    for case in ('clean','conflicting_anchor','third_overlap_anchor','third_overlap_target','stale_anchor','generic_anchor','duplicate_anchor','duplicate_target'):
        a,b,f=fixture(); ac=b['acoustic']
        if case=='conflicting_anchor': b['pairs'].append(dict(rows=[1,3],status='modality_conflict'))
        elif case.startswith('third_overlap'):
            r=a['rows'][0 if case.endswith('anchor') else 1]; a['rows'][2].update(start_ms=r['start_ms']+1,end_ms=r['end_ms']-1)
        elif case=='stale_anchor': ac['anchors'][0]['text']='edited'
        elif case=='generic_anchor': ac['anchors'][0]['identity']='Nam (ước lượng)'; ac['rows'][0]['proposed_identity']='Nam (ước lượng)'; a['rows'][0]['label']='Nam (ước lượng)'; b['pairs'][0]['labels'][0]='Nam (ước lượng)';f['comparisons'][0]['labels'][0]='Nam (ước lượng)'
        elif case=='duplicate_anchor': ac['anchors'].append(dict(row=1,identity='X'))
        elif case=='duplicate_target': ac['rows'].append(deepcopy(ac['rows'][0]))
        try: count=len(proposals(a,b)['results'])
        except ValueError: count='rejected'
        out[case]={'manual_proposals':count,'voice_relation':combine(a,ac,f)['pairs'][0]['voice']}
    return out

if __name__=='__main__': print(json.dumps(run(),indent=2,ensure_ascii=False))
