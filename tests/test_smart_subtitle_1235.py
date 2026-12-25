import pytest
from vnvoice.smart_subtitle_removal import find_subtitle_boxes

def test_invalid_bottom_fraction():
    # A mock OCR module is not enough; validate argument before OCR in integration test.
    import numpy as np
    with pytest.raises(ValueError):
        find_subtitle_boxes(np.zeros((10,10,3),dtype='uint8'),bottom_fraction=0)

def test_module_import():
    from vnvoice.smart_subtitle_removal import remove_hard_subtitles_cpu,make_mask
    assert callable(remove_hard_subtitles_cpu)
    assert callable(make_mask)
