# RC1066 Revision J — Provisional identity and adaptive context recovery

Development checkpoint, based on Revision I, same RC/version. No new model required.

- Existing anonymous identity collector now recognizes a small set of descriptor speech tags (including cô gái), masks quoted narrative evidence, refuses opposing named tags including names missing from the document index, and scopes the temporary label to the source digest and evidence offset. No automatic merging of repeated descriptors. IDs are anchor-local candidates, not a completed character coreference graph.
- Scene AI includes those target-specific candidates and requires both blind phases to return the same candidate plus exact speech-tag citation. The validator rejects invented labels, different target IDs, incomplete citations and explicit named-speaker conflicts. Temporary suggestions remain review-required. They do not enter the cross-chapter name registry and do not count as named answers in gold evaluation. The offline default parser is unchanged.
- On pre-inference context refusal, the scheduler splits targets and, for a singleton, narrows to complete adjacent source rows if needed. It never truncates source rows. An irreducible target remains unresolved and is reported; other groups continue. Smaller context may remove helpful information, so it does not imply higher accuracy. The request budget still applies to actual model calls and checkpoints use the updated policy namespace.
- UI summary shows temporary proposals and irreducible targets. Prior Revision I memory profiles and SQLite evidence remain in place. No new semantic state learned from speculative model answers.

## Verification

`VERIFY_RC1066.bat` includes 15 additional cases; 351 specialized tests passed in the Linux test environment. `BENCHMARK_RC1066_PROVISIONAL.bat "D:\Test\source.txt"` runs full-source scheduling with simulated replies, not Qwen inference. See `reports/rc1066_j_provisional_overflow.json`.

On the supplied story: 637185 characters, 5949 segments, offline unknown 1807. Two direct temporary candidates (both "Cô gái") in the original source; no claim of their canonical identity or that the two are separate actual characters. A synthetic provider echoes exactly those candidates, while the synthetic preflight can refuse every group larger than two targets. In both 4K and 8K scheduling modes, all 2200 eligible targets were processed under that simulation. No named-role improvement measured. Model inference, peak RAM, Windows GUI, and accuracy on independently annotated held-out data remain unverified. Full narrative memory, automatic alias merging and Qwen-first architecture are unfinished. Source-only candidate, not a complete portable offline release.
