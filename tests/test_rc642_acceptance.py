import copy
import pytest
from vnvoice.tts_precision_benchmark import compare

def report():
    return {'rows':[dict(repeat=0,case=0,threads=4,loads=0,seconds=2.,rtf=1.,audio_seconds=2.,rms=.2,quiet_fraction=.1,clipped_fraction=0.)], 'median_rtf':999}

def test_derive_metrics_and_signal():
    a,b=report(),report(); b['rows'][0].update(seconds=1.,rtf=.5,rms=0.)
    r=compare(a,b)
    assert r['speed_ratio']==r['rtf_ratio']==2
    assert r['silent_pairs']==1 and not r['quality_approved'] and not r['production_changed']

@pytest.mark.parametrize('field,value',[('threads',0),('threads',True),('loads',1),('rtf',.1),('audio_seconds',0),('rms',float('nan')),('seconds',float('inf'))])
def test_invalid_evidence(field,value):
    a,b=report(),report(); b['rows'][0][field]=value
    assert not compare(a,b)['comparable']

def test_duplicate_case():
    a=report(); a['rows'].append(copy.copy(a['rows'][0]))
    assert not compare(a,a)['comparable']
