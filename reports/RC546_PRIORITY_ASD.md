# RC546 – Priority ASD scheduling
- Unified review alternates flagged and representative bursts, starting with flagged. No extra frame/call budget or retained crop buffers. Decoder may seek backward between bursts; report returned chronologically. Existing motion-only and unflagged scans retain order.
- Session cache key includes priority windows as allocation changes evidence even with the same selected intervals.
- GUI reports flagged windows with ASD scores and total actual logical ASD calls (including reused evidence). Scores are not calibrated probabilities or verified identity. No automatic writeback.
- Tests use synthetic frames and mock ASD, not model accuracy benchmarks. Windows GUI, model compatibility, actual wall-clock performance and RC522 accuracy comparison not validated. Extra seeks may increase latency.
