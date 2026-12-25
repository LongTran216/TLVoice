# RC864 – Shared Internal Timing Consensus

Selective recovery now checks shared text-position boundaries for whole-window and individual-row confirmation, with the existing 350 ms tolerance. Invalid word evidence is rejected instead of crashing. Different segmentations without corresponding internal boundaries remain only partially comparable. No new model or inference pass is introduced. Existing fallback and independent review policies remain unchanged.

Validation: 302 selected tests, including six new cases, passed under Linux with simulated ASR. No real speech benchmark, full suite, or Windows GUI validation. The policy may reject legitimate overlapping word timestamps; it does not correct disputed timestamps or implement multilingual forced alignment.
