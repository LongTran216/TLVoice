# RC167 validation

Linux, Python source, selected regression tests. Command:

```
PYTHONPATH=src VNVOICE_DATA_DIR=/tmp/vnvoice167test pytest -q tests/test_rc15[5-9]*.py tests/test_rc16*.py tests/test_pipeline_v3.py tests/test_pipeline_integrity_rc21.py tests/test_rc154_resource_director.py
```

132 passed in 6.93s. Five new tests: changed chunk only, exact preview checkpoint and source change, invalid edits, failure preservation, source hash rejection, no replay of external edit plan (first test covers multiple conditions). TTS mocked; FFmpeg exercised by existing tests. No Windows GUI/model/portable validation. Not a full suite.
