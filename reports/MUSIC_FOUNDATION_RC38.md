# RC38 verification
- Full regression on initial RC38: 880 passed, 1 skipped in 39.73s. Final source-download additions covered by targeted suite: 83 passed, including 6 RC38 tests. Full regression not rerun after final small changes.
- Compileall source and scripts successful.
- Qt unavailable on build host; swatch, live preview, tab navigation and geometry not executed in Qt.
- ACE-Step not installed and no actual inference or network download performed. Download tests mock archive; source SHA256 is local only. Metadata compatibility gate does not prove shared runtime compatibility. No automatic dependency or model provisioning.
- Existing theme, effects, workspace geometry, and database retained. Project history moved to Tasks. Music library imports and lists local audio; AI Music uses existing queue and subprocess worker, not production song generation.
