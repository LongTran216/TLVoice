# RC369 – Recovery Checkpoint Compatibility

Five unchanged checkpoint families retain RC368 key namespace: gap-packed-v2, gap-independent-v2, lyrics-gap-v2, lyrics-v1, lyrics-original-review-v2. Audio SHA256, model file identity, options and engine version remain part of key. Unknown engine versions remain release-scoped. Future semantic changes must bump the relevant epoch; no automatic detection of algorithm changes. Existing RC367 or older caches are not migrated. Other ASR stages remain release-scoped. This does not accelerate uncached inference.

125 selected tests passed (39 + 86), including seven new parameterized cases. Version verifier passed. No full pytest, real AI inference, Windows GUI or portable validation performed.
