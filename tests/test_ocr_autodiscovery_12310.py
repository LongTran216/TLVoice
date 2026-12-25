from vnvoice.visual_inspector import discover_tesseract, ocr_diagnostics

def test_missing_executable_does_not_crash(monkeypatch):
    monkeypatch.setattr('vnvoice.visual_inspector.shutil.which', lambda _: None)
    assert discover_tesseract('/definitely/not/a/real/tesseract') is None

def test_diagnostics_has_stable_shape():
    result=ocr_diagnostics('/definitely/not/a/real/tesseract')
    assert {'ready','python_ready','tesseract_path','languages'} <= result.keys()
    assert isinstance(result['languages'],list)
