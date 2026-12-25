# RC725 – Autonomous Production

Translation diagnostics are regenerated from the verified checkpoint on every production run, including resume. This repairs missing or altered diagnostic reports without another translation API call. Full cue metadata is checked on reuse, including karaoke. The manifest distinguishes artifact integrity from semantic accuracy, counts translation warnings and flags content review. Warnings remain advisory: export is not blocked solely by heuristic warnings. No new dependencies/models.

Regression: 127 passed in 5.72s (Linux Python 3.13.5). Integration uses FFmpeg and mocked translation; one translation call across three runs, including a modified and deleted report. No Windows/DPI, real model or full-suite validation. Source archive only.
