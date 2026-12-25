from vnvoice.training_bridge import validate_manifest

def test_manifest_missing_audio(tmp_path):
    p=tmp_path/'manifest.csv'
    p.write_text('audio,transcript\nmissing.wav,missing.txt\n',encoding='utf-8')
    result=validate_manifest(p)
    assert result['total']==1 and not result['ready']

def test_manifest_valid(tmp_path):
    (tmp_path/'clip.wav').write_bytes(b'RIFF')
    (tmp_path/'clip.txt').write_text('Xin chào',encoding='utf-8')
    p=tmp_path/'manifest.csv'
    p.write_text(f'audio,transcript\n{tmp_path / "clip.wav"},{tmp_path / "clip.txt"}\n',encoding='utf-8')
    assert validate_manifest(p)['ready']
