# RC866 – VAD-Supported Long Onset Correction

Balanced/precise boundary refinement can now trim 551–1500 ms of verified digital silence when existing sustained PCM checks pass and a single VAD island begins within 40 ms of the first nonzero sample, ends within 80 ms of the original cue end, covers at least 85% of the remaining cue, and does not cross neighboring cues. Existing short-prefix behavior is unchanged. Text, speaker and end time are preserved by the onset operation. The final audit proposes but does not mutate cues. Report fields: long_onset_adjusted, long_onset_trim_ms.

Synthetic example: cue 0–2000 ms, PCM zero until 1000 ms, VAD 1000–2000 ms; new onset 1000 ms. No additional ASR calls. Weak nonzero prefix, absent or contradictory VAD, insufficient VAD coverage and neighbor crossing preserve the original onset. Thresholds are engineering choices, not calibrated with real speech. No new dependencies or model files. No Windows GUI or real ASR acceptance performed.
