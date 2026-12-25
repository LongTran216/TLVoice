# RC361 – Provisional Speech Alignment

Independent gap review can narrow provisional bounds when normalized token text matches the transcript, token timestamps are finite, ordered and within the PCM, and exact zero padding exists at the edges. Retain all nonzero samples, all token starts, and up to 120 ms guard. Never invent token ends. Require minimum 200 ms; otherwise retain original bounds. Refined proposals remain manual-only and are excluded from bulk ASR-timed selection. Checkpoint key bumped; cache retains refined bounds. Version-specific previous checkpoints are not reused. No dependencies changed.

73 selected tests passed, including 10 new cases. Model metadata and PCM are simulated. No actual model, Windows GUI, full suite, or portable verification. Real recordings with background noise may have no exact zero edges and will retain full region bounds. No measured recall improvement.
