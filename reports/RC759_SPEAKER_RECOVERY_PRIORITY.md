# RC759 – Speaker Recovery Priority

Based on RC758. Local turn corroboration groups eligible cues by the existing acoustic window before inference, then prioritizes windows by descending eligible cue count (stable source-order ties). Same VAD scan and inference budgets, same sample quality, model agreement and per-cue acceptance rules. Exclusions remain respected. Reject out-of-range turn support above 1; check cancellation after the last prediction.

Synthetic regression: two windows with 1 and 3 eligible cues, two classifier calls allowed. Source-order policy selects the first window (one cue); RC759 selects the second (three cues). No real model accuracy or runtime claim. Priority by count can delay isolated cues; a high-count block is not guaranteed to yield accepted results. Planning now scans eligible cues before inference and uses O(n) temporary metadata. No new dependency or model. Existing project labels are not migrated or overwritten automatically.

Regression: 353 passed, 1 skipped in 16.55s. Linux Python environment, no Windows/Qt or actual AI inference validation. Full suite not run. RC758 diagnosis persistence across sessions and broad acoustic reasoning remain outstanding.
