import wave
import numpy as np
from vnvoice import gap_batch_asr as g
from vnvoice.recovery_policy import DecodeBudget
from test_rc987_recovery_pcm_reuse import Empty, OPTS
from test_rc342_acoustic_planning import write


def test_exact_reuse_avoids_pack_copy(tmp_path):
    p=write(tmp_path/'a.wav',np.full(50*16000,2000,dtype=np.int16))
    m=Empty()
    with wave.open(str(p),'rb') as f:
        out=g.recognize_packed(m,f,[(0,12000),(12000,24000),(25000,37000),(37000,49000)],'zh',OPTS,retry=False)
    assert len(m.inputs)==1
    assert out.packed_report['exact_decode_hits']==1
    assert out.packed_report['pack_concat_avoided']==1
    assert out.packed_report['pack_concat_bytes_avoided']==24600*16*4
    assert out.packed_report['remaining_ms']==48000


def test_budget_split_avoids_parent_copy(tmp_path):
    p=write(tmp_path/'a.wav',np.full(48000,2000,dtype=np.int16))
    m=Empty()
    with wave.open(str(p),'rb') as f:
        out=g.recognize_packed(m,f,[(0,1000),(2000,3000)],'zh',OPTS,retry=False,budget=DecodeBudget(1,1.1))
    assert len(m.inputs)==1
    assert out.packed_report['pack_concat_avoided']==1
    assert out.packed_report['pack_concat_bytes_avoided']==2600*16*4
    np.testing.assert_array_equal(m.inputs[0],np.full(16000,2000/32768,dtype=np.float32))
