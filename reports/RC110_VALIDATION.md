# RC110 – Emotional Production & Casting Review
Base: RC109. No dependency changes.
- Editor automatic production now snapshots the optional emotion bank path and source dynamics switch. The existing dubbing engine analyses source audio; a manual emotion report is not transferred to batch.
- The bank and registered variant audio signatures invalidate production checkpoints and finished batch reuse. Disabled alignment or dubbing is rejected for emotional processing.
- Casting table adds dialogue count and summed duration; a representative nonoverlapping source cue can be auditioned separately from the registered voice sample. This is not an audition of newly synthesized speech.
- Emotion bank labels localized to Vietnamese, mapping keys unchanged.
- 34 focused tests passed (including RC107–109, emotional dubbing/review, speaker casting and three RC110 tests). Existing RC109 FFmpeg integration uses simulated TTS. Compileall succeeded. GUI and real model/API not tested. Full regression not run.
- Remaining: independent batch emotion configuration, manual report transfer, shared measured wrapping in batch, true synthesized A/B audition, advanced casting confidence, Timeline 2.0, unified state and resource optimization, full regression and Windows acceptance.
