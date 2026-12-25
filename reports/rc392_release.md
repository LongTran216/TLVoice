# RC392 – Intelligent Speech Recovery & Narrative Intelligence

- Local speech tags and guarded reaction evidence, including a listener-reaction regression test. Preserve source spans and manual confirmations.
- SQLite additive attribution history: automatic output before manual overrides, saved snapshots and previous saved state. Identical stage/version/payload snapshots deduplicate. Export current saved chapter and same-source snapshots as source.txt and attribution.json in a ZIP. Export is explicit and includes full story text. Older versions of source and unsaved edits are not exported; no per-click audit history. Original RC391 automatic history cannot be reconstructed with certainty.
- Merge overlapping recovery target windows before subtracting covered cues. No new models or dependencies.
- Verification: 212 narrative/feedback/shared PCM tests and 167 recovery/workspace regression tests passed. Real supplied SQLite source: 784308 characters, 7147 segments, 3145 unknown, 404 other named suggestions, 24 sound effects; exact source reconstruction. Counts are not measured accuracy: no confirmed dialogue labels in input database. No Windows GUI/DPI, real model or whole-suite acceptance. No claims of measured end-to-end media speedup.
- Private user story and database are not bundled. Tests include short excerpts for local regression.
