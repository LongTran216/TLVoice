# RC808 – Intelligent Media Execution
Base: RC807 source archive. Version: 18.0.8rc808.

Changes: immediate cooperative cancellation of obsolete detail and narration viewport requests when pan, zoom, resize or duration changes; unchanged pan is a no-op. New requests remain debounced 300 ms. Overview extraction uses a bounded eight-entry successful-result cache with striped single-flight locking, source signature validation and copied result lists. Partial results retry. Existing persistent cache and foreground resource policy retained.

Verification: headless controller tests, concurrent extraction simulation, actual synthetic FFmpeg media test and targeted regression. Six simultaneous identical overview requests require eight frame extractions rather than up to 48 when persistent cache is disabled. This is a call-count test, not a wall-clock speed claim.

Limitations: no Windows Qt/DPI acceptance, no real long-video or model benchmark; no changes to ASR or global FFmpeg scheduler. Full application regression not run. Source package, not bundled offline runtime.
........................................................................ [ 93%]
.....                                                                    [100%]
77 passed in 4.79s
