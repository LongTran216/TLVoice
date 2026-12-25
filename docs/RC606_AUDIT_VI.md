# RC606 – TTS Verification Session Reuse

- Reuse ASR transcripts for byte-identical audio within a single verification invocation, including without persistent checkpoint. CER is recomputed separately for each expected text.
- Bounded LRU: 512 entries, at most 65,536 characters per entry. No persistent cache format change. SHA-256 checked before and after fresh inference; no reuse when file changes. Single uncached chunk avoids extra hashing.
- Check cancellation after resource admission and before inference.
- 100 selected tests passed (2.44 s), including 4 new cases. No real model, Windows GUI or full-system benchmark performed. Unique files can incur extra hashing; no claim of end-to-end acceleration. INT8 and experimental cache promotion deferred.
