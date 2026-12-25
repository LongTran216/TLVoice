# RC836 – Acoustic Evidence Fusion

Changes: both head and tail extensions now reject exact-zero runs of at least 160 samples (10 ms at 16 kHz), even across 20 ms RMS block boundaries. The existing RMS, VAD, neighbour, source-edge and karaoke protections remain. Ambiguous regions are retained for review; no lexical conclusion from silence. Ordinary zero crossings remain accepted in the synthetic test. The conservative guard may defer legitimate stop consonants or natural pauses; no real-speech calibration yet.

Explicit unresolved PCM/VAD boundary evidence (40–1500 ms) now enters CTC candidate ranking, even where a nearest VAD boundary is below the prior ranking threshold. Per-minute candidate cap and subsequent inference budget remain. CTC model compatibility is unchanged (Chinese only for this path). Extra candidates can increase work within the existing budget or displace other candidates. No new model, multilingual alignment or automatic lexical recovery implemented. Preview/export unchanged.

Validation: 77 selected tests passed in 2.17s (Python 3.13.5, Linux). Includes 11 parametrized/new cases, synthetic PCM and algorithm tests, not a real-speech benchmark. Windows/Qt/DPI, full test suite and real model validation remain pending. Source ZIP only.
