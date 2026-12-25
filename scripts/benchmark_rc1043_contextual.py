"""Native WAV PCM, simulated classifier; compare the same fixture on two releases."""
import json
import tempfile
from pathlib import Path
import wave
import numpy as np
from vnvoice import __version__
from vnvoice.voice_classifier import analyze_cues, UNKNOWN
from vnvoice.speaker_identity import reconcile_groups, binary_context_decisions
from vnvoice.speaker_quality import CueAssessment


def run(repeated):
    regions=[(0,1500),(2000,3500),(4000,4700),(5000,6500)]
    pcm=np.zeros(6500*16,dtype='<i2')
    for i,(a,b) in enumerate(regions):
        frequency=.1 if repeated and i!=2 else .1+.01*i
        pcm[a*16:b*16]=(10000*np.sin(np.arange((b-a)*16)*frequency)).astype('<i2')
    calls=0
    def infer(x):
        nonlocal calls
        calls+=1
        return [.81,.19] if len(x)<16000 else [.98,.02]
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'fixture.wav'
        with wave.open(str(p),'wb') as w:
            w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(pcm.tobytes())
        results=analyze_cues(p,regions,classifier=infer,gate=lambda x:[(0,len(x))],collect_pcm_identity=True)
    assessments=[CueAssessment('A',.96,False,False)]*4
    binary,profiles=binary_context_decisions(regions,assessments,results,results.timing)
    results[2]=(UNKNOWN,.6)
    groups,combined_profiles=reconcile_groups(regions,assessments,results,results.timing)
    return dict(distinct_anchor_pcm=len(set(results.region_digests[i] for i in (0,1,3))),
                classifier_calls=calls,binary_context_candidate=binary[2][1]=='context_corroborated',
                binary_profile=bool(profiles),combined_profile=bool(combined_profiles),
                combined_inferred=groups[2][0]!=UNKNOWN,
                direct_labels_preserved=all(groups[i]==results[i] and binary[i][0]==results[i] for i in (0,1,3)))

if __name__=='__main__':
    print(json.dumps({'version':__version__,'repeated':run(True),'distinct':run(False)},indent=2))
