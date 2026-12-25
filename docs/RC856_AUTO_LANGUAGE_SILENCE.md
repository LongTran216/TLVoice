# RC856 — Auto-language silence guard

Speech-First's optional exact-silence review policy now applies before language detection, including empty or populated checkpoints. A silent core cannot set the task language or trigger inference. A wholly silent task returns unknown (`auto`) without fabricating a checkpoint. Nonzero samples remain eligible. Validate mono 16 kHz PCM16 and source bounds before cache use. Record skipped window/sample counts in acoustic telemetry (window lengths include context). Existing normal recognition policy is unchanged.

Six new test cases cover cached/uncached auto-language, wholly silent audio, stereo, wrong sample rate and out-of-source bounds. 232 selected tests passed on Linux with mocked ASR and synthetic PCM. No real model/Windows benchmark. Exact zero is not speech classification; skipped regions may have wrong cue timing. Extra PCM reads may occur on empty checkpoint hits in conservative mode. No new dependency or model.
