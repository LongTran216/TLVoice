# Speaker Refinement Development
Base: Precision Cue Alignment. No stable release claim.

- Targeted pytest: 36 passed in 2.12 seconds (Linux).
- Command: PYTHONPATH=src python -m pytest -q tests/test_speaker_refinement.py tests/test_sherpa_rc2.py tests/test_voice_classifier.py tests/test_speech_timing.py tests/test_speaker_supervisor.py tests/test_speaker_132.py tests/test_speaker_134.py tests/test_speaker_1411.py
- compileall src scripts passed.
- Embedding API reference: https://github.com/k2-fsa/sherpa-onnx/blob/master/python-api-examples/speaker-identification.py
- Model inference not verified; threshold 0.88 experimental; no accuracy benchmark; full suite not run. Windows not tested.
- Optional bandpass 70–6000 Hz for analysis only, not source separation. Default off. PowerShell: $env:VNVOICE_SPEECH_FILTER = 'bandpass'; uv run vnvoice. Disable: Remove-Item Env:VNVOICE_SPEECH_FILTER.
