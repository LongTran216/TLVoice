import pytest
from vnvoice.native_music import request_data, lyric_density, log_progress, stage_metrics, audio_metrics, VAE_PROFILES

def test_duration_and_lyrics():
    text='[Verse]\n'+'lời hát '*100
    assert request_data(120,True,lyrics=text)['lyrics']==text.strip()
    assert lyric_density(text,30)['warning']
    assert not lyric_density(text,120)['warning']
    for n in (0,181,15.5):
        with pytest.raises(ValueError):request_data(n)

def test_progress():
    assert log_progress('[DiT] Step 1/8')[0] < log_progress('[DiT] Step 8/8')[0]
    assert log_progress('[DiT] Step 8/8\n[VAE] Tiled decode: 4 tiles')[0]==75
    assert log_progress('[VAE] Tiled decode done')[0]==95
    assert stage_metrics('[DiT-Generate] Total: 52754.0 ms\n[VAE-Decode Batch0] Decode: 91511.8 ms')=={'dit_seconds':52.754,'vae_seconds':91.512}

def test_audio():
    assert audio_metrics(b'\xff\x7f\x00\x80')['clipped_samples']==2
    assert VAE_PROFILES['safe']==(256,32)
