import pytest
from vnvoice.subtitle_ai import vad_options

def test_profiles_independent():
    assert vad_options('sensitive')['threshold'] < vad_options('balanced')['threshold']
    assert vad_options('noisy')['threshold'] > vad_options('balanced')['threshold']

def test_copy():
    x = vad_options('balanced'); x['threshold'] = 0
    assert vad_options('balanced')['threshold'] == .50

def test_invalid():
    with pytest.raises(ValueError): vad_options('unknown')
