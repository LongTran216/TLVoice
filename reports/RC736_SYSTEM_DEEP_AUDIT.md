# RC736 – System Deep Audit

Scope: release/startup/acceptance consistency audit of RC735, not a complete architectural audit.

- The launcher writes src/.vnvoice-source-release after bytecode cleanup. RC735 fingerprinted this mutable runtime marker, causing false source-integrity failures when the marker changed during acceptance. Exclude it; bump acceptance schema to 6 because digest semantics changed. Source code and assets remain covered. Do not compare schema-5 and schema-6 hashes directly.
- VERIFY_ACTIVE_INSTALL.py now invokes the same source preparation and verification as the launcher even without --repair; --repair still forces cleanup. This verifies the source a new launcher invocation would select, not a running process. No model files are removed.
- The shipped stale marker remains intentional: first startup must clear old bytecode when upgrading over a previous installation.

Validation: 26 targeted tests passed, including actual subprocess startup preparation with stale timestamp bytecode and fingerprint invariance. Linux environment; no Windows GUI/model benchmark or full regression. No new dependencies. Source ZIP only.
