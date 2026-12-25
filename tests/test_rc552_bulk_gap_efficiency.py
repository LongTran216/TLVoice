import wave
from types import SimpleNamespace as S
from vnvoice import dialogue_recovery as dr, decoded_audio_cache, model_manager, region_asr
from test_rc339_gap_packing import pcm, segment


def run(tmp_path, monkeypatch, mode):
    source=pcm(tmp_path/'x.wav',10); mp=tmp_path/'model'; mp.mkdir()
    monkeypatch.setattr(decoded_audio_cache,'prepare_audio',lambda src,dst,**kw: dst.write_bytes(source.read_bytes()) and {})
    monkeypatch.setattr(model_manager,'inspect_model',lambda *a:{'ready':True,'path':str(mp)})
    class M:
        calls=[]
        def transcribe(self,x,**kw):
            self.calls.append(len(x))
            # Context starts 600ms before target. Primary is intentionally empty.
            return iter([segment(.7,1.0,'补充')] if len(x)>16000 else []),S(language='zh')
        def close(self,retain=False): pass
    m=M(); monkeypatch.setattr(region_asr,'_LazyRegionModel',lambda *a:m)
    out=dr.recognize_timeline_regions.__wrapped__(source,[(1000,1500)],'zh','small',recovery_mode=mode)
    return m,out


def test_balanced_uses_real_context_not_second_pack(tmp_path,monkeypatch):
    m,out=run(tmp_path,monkeypatch,'balanced')
    assert len(m.calls)==2 and m.calls[0]==8000 and m.calls[1]>16000
    assert out.packed_report['alternate_calls']==0
    assert [(c.start_ms,c.end_ms,c.text) for c in out]==[(1100,1400,'补充')]
    assert out.bulk_review_report['review_keys']==[(1100,1400,'补充')]
    assert out.bulk_review_report['context_only_retry']
    assert out.recovery_budget_report['calls']==2


def test_fast_remains_primary_only(tmp_path,monkeypatch):
    m,out=run(tmp_path,monkeypatch,'fast')
    assert len(m.calls)==1 and not out
    assert not out.bulk_review_report['context_only_retry']


def test_fingerprint_shared_across_engines(tmp_path):
    from vnvoice.asr_checkpoint import AudioFingerprintSession,checkpoint_path
    p=pcm(tmp_path/'x.wav',1); m=tmp_path/'m';m.mkdir()
    fp=AudioFingerprintSession(tmp_path)
    a=checkpoint_path(tmp_path,p,m,['gap-packed-v2'],fingerprints=fp)
    b=checkpoint_path(tmp_path,p,m,['gap-independent-v2'],engine='sherpa-onnx',fingerprints=fp)
    assert a!=b and fp.report['pcm_hash_reads']==1 and fp.report['pcm_hash_hits']==1
    assert fp.report['pcm_hash_bytes']==p.stat().st_size
