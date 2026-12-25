# RC475 – Unified Recognition Intelligence (experimental)

Packed and deep residual decoding now salvage affordable complete subgroups when the full group does not fit the remaining decode budget. Existing full-group planning remains unchanged when affordable. A long first target cannot block shorter later targets. The shared ledger still charges real decoded duration, including packed separators or real context. Cached full packs are checked before splitting. No new model, dependency, VAD or decoder. Native timestamps and manual approval remain unchanged. GUI result summary reports split counts.

Synthetic PCM/fake decoder tests: three 500 ms windows, one call and 1.6 s packed budget: old plan deferred all three; new plan decodes two windows plus 600 ms separator, defers one; mocked timestamps map back to source. Deep context, one call and 1.7 s: one window processed rather than none. These measure scheduling only, not speech accuracy. Smaller groups can reduce context and may change model accuracy; real-media benchmark required. No wall-time improvement claimed; unused budget may now be spent productively. No global cross-engine deduplication or new confidence fusion. Windows GUI/DPI and model inference not tested. Source only.

715 RC4xx tests passed, including seven new tests; compileall passed.
