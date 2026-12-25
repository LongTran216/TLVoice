# RC742 – Natural Voice Production

Baseline RC741. Optimize `compress_digital_pauses` in `subtitle_dubbing.py` by identifying zero-run transitions instead of enumerating every nonzero sample. Preserve internal-only selection, minimum pause length, retained pause, budget, midpoint removal and earliest-first tie handling. No change to TTS model, alignment policy or cache format. Existing nonzero samples remain unchanged.

Benchmark: deterministic synthetic 25-second mono PCM16 at 24 kHz, five repeated blocks of 100000 random voiced samples and 20000 zeros, remove budget 30000 samples. Separate Python processes loading RC741 and RC742; 12 iterations each, discard first two, median remaining 10 including WAV read/write. RC741 6.4415 ms; RC742 2.0325 ms; both 570000 samples output. Not a model inference benchmark; OS file cache likely warm.

25 new cases: 20 randomized PCM equivalence tests, four edge/no-pause cases, one equal-length tie case. 117 targeted tests passed in 5.06s. No full suite, real TTS inference, subjective listening or Windows acceptance. Source-only ZIP.
