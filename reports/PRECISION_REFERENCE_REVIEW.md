# 18.0.6rc6 — Reference and subtitle review
Base: exact 18.0.6rc5 source archive. No dependency changes.
- Opt-in deep clone reference audit: existing streaming signal check, local Whisper transcript CER when supplied, Sherpa speaker-label evidence with union support >=500 ms, cancellation, GUI worker, installed Whisper selection. Max reference 30 s. No music/noise classification or identity verification. No automatic rejection. Actual model inference unverified.
- Subtitle audit: navigable modal issue list, including single Han fragments; jumps to original row and media time without rewriting text/timing. GUI execution unverified (no Windows acceptance).
- 30 targeted tests passed, including synthetic audio and mocked engines. Full suite timed out after 43%; no complete regression result. Python compileall passed.
- All prior incomplete gates retained: acoustic model bundle and real inference, CER/DER, TTS verification quality, dynamic ROI, restoration, mastering, full Inspector, unified runtime, native Windows DPI and clean portable. Not a stable release.
