# RC696 – Timeline dirty thumbnail optimization
Based on RC695. Thumbnail painting uses dirty horizontal bounds, retaining original tile geometry and midpoint. Empty intersections with the source video return no tiles.
Synthetic example: 1920px canvas, 184px label, 72px tile, 8px dirty strip: 25 full viewport tiles versus 1 dirty tiles. This counts candidate image operations, not measured GUI speed.
5000 randomized geometry comparisons. Regression: 35 passed, 2 skipped.
No ASR/TTS changes. GUI Qt/Windows DPI and real playback latency not tested. Closed-loop subtitle workflow remains pending.
