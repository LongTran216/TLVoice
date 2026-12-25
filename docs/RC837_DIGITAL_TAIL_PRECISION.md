# RC837 – Unified Speech Boundary Precision

- Unify precise-mode exact digital tail trimming with the protected PCM/VAD boundary pass. Preserve chronological overlap, invalid timing, Karaoke and empty cue guards.
- Increase bounded tail lookback from 650 to 1560 ms. Keep 40 ms padding, minimum 80 ms removal, 100 ms remaining cue and audible evidence threshold. Preserve every nonzero sample in the inspected tail; do not trim wholly silent windows. This is not a speech classifier or forced alignment.
- Reuse the same trim rule in the read-only final timing audit, exposing digital_tail_candidates; failed reads keep audit partial. Balanced mode only reports these candidates, fast mode remains unchanged.
- Synthetic regression: 500–2000 ms cue, active PCM 500–1000 ms, becomes 500–1040 ms in precise mode. Prior 650 ms window contains only zeros, so prior trim cannot act. Quiet sample at 1800 ms preserved. Overlaps protected in both display orders.
- 84 selected tests passed in 2.92 s, 7 new parametrized cases. No real model or Windows/Qt/DPI validation. No multilingual forced alignment added. The wider scan increases bounded PCM reads and may conservatively preserve noise. Preview/export unchanged. Source ZIP only; no new dependencies.
