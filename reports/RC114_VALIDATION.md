# RC114 — Smart Audio Audit

Base: RC113. Added opt-in full audio decode audit, SBR-triggered conditional AAC-LC conversion in production, report checkpoint with compatible artifact signature, full-log bounded-memory SBR scanning, and source audit button. Existing defaults unchanged; no new dependency. Existing queue fields remain compatible.

Validation: 36 focused tests passed (including real FFmpeg clean input and conversion with simulated warning). Full regression interrupted by execution timeout at approximately 19%, no final result. Python source AST validation completed. No Windows Qt or AI inference test. No actual defective SBR sample available. Strict decode failure stops rather than repairs; only Reserved SBR warnings trigger automatic conversion; other warnings are recorded. Source without audio may fail audit. Conversion still restricted to single video/audio and up to two channels. Full decode incurs extra work. Checkpoint reuse is within the same production configuration, not a shared cross-engine cache.

Outstanding: shared audio cache, automatic diagnosis of other codec faults, multi-block drag, independent bilingual tracks, Adaptive Dubbing Pro, full regression, resource benchmarks and GUI validation. Retain RC107–113 outstanding scope.
