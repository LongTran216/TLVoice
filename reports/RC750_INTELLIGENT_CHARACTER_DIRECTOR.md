# RC750 – Intelligent Character Director

Base: RC749. Changes in speaker_identity_verify.py; no model/dependency changes.
- Rival single-span timing now accepts leading/trailing gap flags only, using the original cue-bound and minimum-duration checks. Other flags remain rejected. A close rival vetoes contextual inheritance even if gender is unknown.
- Own anchors require finite Sherpa score in [0.85, 1], valid single-span timing and direct classifier score in [0.95, 1]. This prevents invalid anchors from displacing valid samples.
- Cancellation checked after extraction (including backend errors); no successful identity verdict after a cancellation detected in inference.
- Existing thresholds, budget, distinct PCM and direct votes unchanged. No changes to visual fusion, voice assignment or manual roles.

Regression: 312 passed, 1 skipped in 12.70s; six new parametrized cases. Command: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 QT_QPA_PLATFORM=offscreen python -m pytest -q tests/*speaker*.py tests/*identity*.py tests/*acoustic_fusion*.py tests/test_rc729_deep_speaker.py tests/test_rc739*.py tests/test_rc750*.py --disable-warnings

Synthetic embeddings only: no measured DER, gender accuracy or inference speed on real video. No full-suite rerun, Windows/Qt/runtime acceptance or production certification. Source ZIP only.
