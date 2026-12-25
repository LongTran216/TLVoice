# RC108 – Advanced Speech & Production Integration
Base RC107. No new dependencies.
- Gap recovery budget now allows short clips a minimum opportunity for two-pass verification, bounded by twice source duration and 180 seconds. Gap cache namespace updated. No change to acceptance thresholds.
- Batch supports optional gap recovery and ASR glossary; editor-origin batches snapshot subtitle styling. Batch line wrapping and Mixer Pro not yet integrated.
- Casting suggestions share conservative allocator with manual auto-bind, preserve existing assignments and prefer unused tagged voices.
- Replaced two obsolete RC102 tab assertions with checks of current approved editor/audio disclosure layout.
- Targeted tests: 51 passed; added RC108 tests and updated RC102 tests: 7 passed. compileall passed. No full regression, Qt Windows, real AI model or Gemini API tests performed.
- Outstanding: full RC107 scope (emotion director, timeline, adaptive dubbing, unified state, resource optimization, batch mixer and wrap), plus real ASR/OCR accuracy benchmark. No accuracy gain quantified.
