# RC171 validation
Base: RC170 ZIP. Linux / Python, not target Windows.
Group A: 155 passed, 1 skipped (selected speaker, classifier, speech timing, RC159, RC170, RC156, RC157, RC151, RC169, acceptance tests).
Group B: 318 passed (tests/test_rc1[3456]*.py tests/test_pipeline*.py tests/test_rc170_recognition_acceptance.py tests/test_rc171_speaker_intelligence.py tests/test_sherpa_rc2.py tests/test_sherpa_models_rc3.py).
Groups overlap; do not sum. Six new tests: selective secondary (6 primary samples, 4 secondary instead of 6), no secondary for rejected pair, secondary veto, nested/touching intervals, actual speech duration, out-of-cue VAD. Synthetic embeddings, no true Sherpa/voice classifier inference. Existing FFmpeg integration tests ran in selected suite. No full suite, target GUI, Windows portable, real inference benchmark or DER acceptance. RC170 experiment status unchanged.
