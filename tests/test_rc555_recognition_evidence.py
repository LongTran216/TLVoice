import threading
from pathlib import Path
import numpy as np
from test_rc551_point_asr import mock_worker, make_wav
from test_rc149_pipeline_recovery import make_pcm, run, Model
from vnvoice import point_asr as p, model_manager
from vnvoice.asr_checkpoint import prune_cache


def test_point_reuses_primary_and_residual(tmp_path,monkeypatch):
    src,calls=mock_worker(tmp_path,monkeypatch)
    model=tmp_path/'model.bin'; model.write_bytes(b'weights')
    monkeypatch.setattr(model_manager,'inspect_model',lambda m:{'ready':True,'path':str(model)})
    monkeypatch.setattr(p,'residual_window',lambda *a:(1000,2000))
    cp=tmp_path/'cache'
    first=p.recognize_point.__wrapped__(src,10000,14000,'en','small',checkpoint_dir=cp)
    again=p.recognize_point.__wrapped__(src,10000,14000,'en','small',checkpoint_dir=cp)
    assert first.point_report['calls']==2
    assert again.point_report['calls']==0 and again.point_report['cache_hits']==2
    assert again.point_report['review_keys']==first.point_report['review_keys']
    assert [(c.start_ms,c.end_ms,c.text) for c in again]==[(c.start_ms,c.end_ms,c.text) for c in first]
    model.write_bytes(b'changed weights')
    third=p.recognize_point.__wrapped__(src,10000,14000,'en','small',checkpoint_dir=cp)
    assert third.point_report['calls']==2 and third.point_report['cache_hits']==0


def test_checkpoint_pruning_recognizes_new_and_old_stage_names(tmp_path):
    root=tmp_path/'cache'; root.mkdir(); folder=root/('a'*64); folder.mkdir()
    for name in ['point-retry-0-2000-'+'b'*16+'.json','rc149-0-16000-band-gain-4.json','rc149-0-16000-rc553-context-raw-6.json','unrelated.json']:
        (folder/name).write_text('example')
    prune_cache(root,root/('c'*64),max_bytes=0,max_entries=0)
    assert sorted(p.name for p in folder.iterdir())==['unrelated.json']


def test_changed_signal_rejects_same_stage_checkpoint(tmp_path):
    import wave
    p=make_pcm(tmp_path); cp=tmp_path/'cp'
    first,stats=run(Model(['好','好']),p,[],[(16000,32000)],checkpoint=cp)
    assert first and stats['decode_calls']==2
    with wave.open(str(p),'wb') as f:
        f.setparams((1,2,16000,0,'NONE',''))
        f.writeframes((9000*np.sin(np.arange(160000)*.23)).astype('<i2').tobytes())
    out,stats=run(Model(['新','新']),p,[],[(16000,32000)],checkpoint=cp)
    assert out[0].text=='新' and stats['cache_hits']==0 and stats['decode_calls']==2
