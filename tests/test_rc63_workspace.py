from vnvoice.timeline_math import thumbnail_tiles, drag_mode

def test_zoom_tiles_bounded():
    tiles=thumbnail_tiles(-100000,200000,105,905,42)
    assert 1 <= len(tiles) <= 21
    assert all(0<w<=42 for _,w in tiles)

def test_drag_short_and_forced():
    assert drag_mode(101,100,110)=='move'
    assert drag_mode(101,100,200,True)=='move'
    assert drag_mode(101,100,200)=='left'
    assert drag_mode(150,100,200)=='move'

def test_narration_waveform(tmp_path):
    import shutil, subprocess, pytest
    from vnvoice.timeline_media import audio_peaks
    if not shutil.which('ffmpeg'): pytest.skip('FFmpeg unavailable')
    path=tmp_path/'voice.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440','-t','1',str(path)],check=True)
    peaks=audio_peaks(str(path),path.stat().st_mtime_ns,2000)
    assert max(peaks[:128])>0.01 and max(peaks[130:])==0
