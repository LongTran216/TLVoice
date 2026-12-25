# RC697 – Adaptive Rendering

Based on RC696. Restrict ruler ticks to dirty horizontal bounds including conservative label overhang. Skip source video and original waveform drawing when dirty vertical bounds do not intersect the corresponding track. Retain global ruler grid and existing thumbnail and waveform geometry.

Regression: 34 passed, 2 skipped; 5,000 seeded randomized geometry cases. Syntax compilation passed. Qt GUI / Windows DPI / FPS / RAM / real ASR not measured. No layer bitmap cache or ASR pipeline changes. This is a source-only upgrade, no new dependencies.
