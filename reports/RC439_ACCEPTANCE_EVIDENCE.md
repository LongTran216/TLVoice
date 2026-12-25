# RC439 – Acceptance evidence integrity

Base RC438. Production acceptance now preserves valid JUnit counts from failed probes, distinguishes missing evidence from zero tests, summarizes validated shard results, and adds project root to PYTHONPATH. Schema 4. No model or dependency changes. No changes to media or narrative inference.

Verification: full RC438 collection 4212 tests; full execution exceeded the tool limit after ~15%, one skip visible, no failure visible in partial output. Not a pass. RC439 targeted acceptance + RC400–439 group 437 passed; RC330–369 + recent media/runtime group 250 passed; groups overlap. Python 3.13.5 Linux; target Windows 11 Python 3.11 and PySide6 unavailable. No actual AI inference, quality or RAM certification. No release certification. 

Run on target from project root: `VERIFY_PRODUCTION.bat --output reports\acceptance_rc439 --tests --test-shard-size 20 --timeout 900` (new output directory). Add `--models --speech "D:\path\speech.wav" --model medium` for local smoke. Reports contain per-shard statuses and validated counts; skipped tests keep acceptance incomplete. Offline flags are not network isolation.
