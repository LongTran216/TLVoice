# 18.0.5rc25
Base: rc24 Grouped Fusion & Reference Quality. No new dependencies.
Changes: translation structural audit in GUI, signal gate and retry for long TTS GUI, coverage benchmark, hybrid path helper and regression test correction.
Testing Linux Python 3.13.5: 30 targeted passed; initial full suite reported 621 passed, 1 failed, 1 skipped (obsolete source-string assertion for hybrid path; outer execution timed out after pytest summary). After replacement with behavioral assertions: 13 targeted passed, compileall passed. Full suite not rerun after final change. No Windows GUI or actual model inference. No semantic quality claims. See docs/BACKLOG.md.
