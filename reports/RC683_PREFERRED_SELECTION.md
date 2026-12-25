RC683 – Multi-Evidence Recognition Ranking
Based on completed RC682. Added a conservative preferred-selection button to mixed review.
Unwarned candidates are ordered by validated speech-map overlap (additions only), then time and row. The complete selection is validated first; if rejected, bounded greedy fallback validates each trial (128 candidates max). Warned candidates, including conflict groups, remain manual. This is not a calibrated accuracy score or a global optimization. Existing select-all and final transaction validation remain unchanged.
Regression: 50 passed, 1 skipped; GUI not tested. No ASR model inference, no WER/CER benchmark, no independent Balanced/Deep arbitration or word-level ranking. No new dependencies.
