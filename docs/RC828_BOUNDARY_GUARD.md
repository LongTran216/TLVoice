# RC828 – Speech Boundary Guard

Based on RC827. Chronological neighbour lookup preserves original display order and detects nested earlier overlaps. Clip speech-map intervals to PCM bounds, enforce tail budget in samples, include the final partial energy block, and protect karaoke/blank cues from digital-tail trimming. These are conservative guards, not forced alignment or lexical evidence. Existing RC827 preview/export changes are unchanged. No model or dependency additions.

Selected regression: 76 passed, Linux Python 3.13.5. Includes six new synthetic PCM cases. The first test iteration used a fixture whose silent fragment was mixed with an audible block; corrected the fixture to isolate the previously ignored final partial block. No real ASR benchmark, full regression, or Windows/Qt runtime acceptance. Energy checks cannot establish speaker identity or lexical correctness. Large or ambiguous tails remain unresolved. A VAD interval clipped at EOF is still an estimate.
