import copy
import hashlib
import io
import numpy as np
import pytest
from vnvoice import visual_model_setup as setup
from vnvoice.visual_face_review import plan, review, normalize, iou
from test_rc528_av_fusion import fixture


def data(labels=('A','B')):
    a,v=fixture((3.,-1.))
    original=copy.deepcopy(v['bursts'][0]); a['rows']=[];v['bursts']=[]
    for i,label in enumerate(labels):
        start=i*3000
        a['rows'].append(dict(row=i+1,start_ms=start,end_ms=start+2000,label=label,locked=True))
        b=copy.deepcopy(original); b['start_ms']+=start;b['end_ms']+=start
        for f in b['frames']:
            f['actual_ms']+=start
            for j,x in enumerate(f['faces']): x['box']=[.1+j*.4,.2,.2,.3]
        v['bursts'].append(b)
    return a,v


def unit(i=0):
    x=np.zeros(128);x[i]=1;return x


def test_split_readonly():
    a,v=data(); old=copy.deepcopy((a,v));r=review(a,v,lambda *_:unit())
    assert r['attempts']==4 and r['pairs'][0]['status']=='possible_split_label'
    assert (a,v)==old and 'embedding' not in str(r)


def test_merge():
    a,v=data(('A','A'));r=review(a,v,lambda ms,box:unit(int(ms>=3000)))
    assert r['pairs'][0]['status']=='possible_merged_label'


def test_inconsistent_and_missing():
    a,v=data(); assert review(a,v,lambda ms,box:None if ms>3000 else unit())['pairs']==[]
    assert review(a,v,lambda ms,box:unit(int(ms%3000>800)))['valid_windows']==0


def test_budget_and_balance():
    a,v=data(('A','A','A','B')); assert [p['row'] for p in plan(a,v,2)]==[1,4]
    with pytest.raises(ValueError): plan(a,v,49)
    with pytest.raises(InterruptedError): review(a,v,lambda *_:unit(),cancel=lambda:True)


def test_invalid_vectors():
    for x in (np.zeros(128),np.ones(127),np.full(128,np.nan)):
        with pytest.raises(ValueError): normalize(x)
    assert iou((0,0,1,1),(0,0,1,1))==1


def test_sface_download(tmp_path,monkeypatch):
    data=b'model'; monkeypatch.setattr(setup,'SFACE_SHA',hashlib.sha256(data).hexdigest())
    p=setup.sface_path(tmp_path);setup.fetch_sface(p,lambda *a,**k:io.BytesIO(data))
    assert setup.valid_sface(p)
    setup.fetch_sface(p,lambda *a,**k:pytest.fail('download'))
    p.write_bytes(b'bad')
    with pytest.raises(ValueError): setup.fetch_sface(p)
    assert p.read_bytes()==b'bad'


def test_sface_bad_download_cleanup(tmp_path):
    p=setup.sface_path(tmp_path)
    with pytest.raises(ValueError): setup.fetch_sface(p,lambda *a,**k:io.BytesIO(b'bad'))
    assert not list(p.parent.iterdir())
