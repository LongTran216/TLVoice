# RC172 validation
Base RC171. Linux/Python; synthetic TTS and real FFmpeg in timing integration tests. No native model or Windows GUI acceptance.
- 8 new test cases: 4 invalid durations, shared tempo policy, exact occupied sample span, review/export agreement, reflow before padding/pause recovery.
- Broad selected run: 378 passed in 23.01s. Command: `python -m pytest -q tests/test_rc1[34567]*.py tests/test_pipeline*.py tests/test_sherpa_rc2.py tests/test_sherpa_models_rc3.py tests/test*dub*.py tests/test_pause_recovery_rc25.py tests/test_smart_alignment_rc24.py` (initialized DB; VNVOICE_DATA_DIR isolated, PYTHONPATH=src). Earlier runs overlap; not summed.
- AST syntax checked for source Python files. Actual WAV output frame counts and nonoverlapping sample spans verified on synthetic tone input. No real voice naturalness/speed benchmark.
- Full suite, native models, GUI, Portable offline unverified. No change to experimental default settings.
