import pytest
from vnvoice.typography_library import TypographyLibrary
from test_rc280_typography_presets import P, S


def test_library_lifecycle(tmp_path):
    lib = TypographyLibrary(tmp_path)
    data = {'schema':1, 'style':S, 'layout':P}
    a = lib.add('Tiên hiệp', data)
    b = lib.duplicate(a, 'Bản sao')
    assert a != b and lib.get(b)[1] == data
    lib.rename(a, 'Mẫu mới')
    assert lib.get(a) == ('Mẫu mới', data)
    assert len(lib.list()[0]) == 2
    lib.delete(a)
    assert lib.get(b)[1] == data
    assert len(lib.list()[0]) == 1


def test_invalid_and_isolation(tmp_path):
    lib = TypographyLibrary(tmp_path)
    data = {'schema':1, 'style':S, 'layout':P}
    a = lib.add('Mẫu', data)
    (tmp_path/'broken.json').write_text('broken')
    assert lib.list()[1] == 1
    with pytest.raises(ValueError): lib.get('../outside')
    with pytest.raises(ValueError): lib.rename(a, '')
    with pytest.raises(ValueError): lib.add('bad', data | {'position':1})
    assert lib.get(a) == ('Mẫu', data)
    assert (tmp_path/'broken.json').exists()
