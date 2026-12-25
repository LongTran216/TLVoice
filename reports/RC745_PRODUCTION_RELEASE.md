# RC745 – Production Release Candidate

Base: RC744. Version: 18.0.6rc745.

Acceptance now validates five individual DPI reports (100%, 125%, 150%, 175%, 200%) in addition to the summary, requires exact expected filenames, integer zero exit code, explicit true validity, matching Qt scale, SMOKE_PASS and nonempty checks all explicitly true. Stale evidence is cleared on revalidation. Schema 7. Existing mock fixtures updated to supply the stronger evidence; old schema 5 assertion was outdated since RC736. Ten new test cases cover valid, missing, malformed, mismatched, failed and empty evidence, and invalid summary metadata.

Targeted regression: 193 passed, 1 skipped in 21.04s, Python 3.13.5 Linux. Initial run 183 passed, 10 failed, 1 skipped because subprocesses could not import vnvoice. Rerun with explicit root/src PYTHONPATH, isolated VNVOICE_DATA_DIR and init_db passed. See both logs. Full RC744 exploratory run interrupted before completion; not accepted as release evidence. No full RC745 suite completed. No PySide6, Windows 11 Python 3.11, actual AI models, real quality fixtures or packaged offline runtime validated. Release certification remains false. No new model/dependency. This is source-only candidate, not production certification.

Windows acceptance from project root (new output directory required):
` .\VERIFY_PRODUCTION.bat --output reports\rc745_acceptance --tests --test-shard-size 25 --models --speech D:\samples\speech.wav --model medium `

This runs smoke checks only, not quality certification. Use real speech WAV and locally installed models. Real CER/WER/DER, TTS listening, physical DPI and Portable Offline certification remain pending.
