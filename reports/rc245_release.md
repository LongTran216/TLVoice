# RC245 – Smart Dialogue Inspector
Base: RC244 Dialogue Evidence Workspace.

- Inspector provides previous/next suspected gap navigation, wrapping at ends; selected region is skipped on subsequent navigation. Source signature and current cue coverage are revalidated before seeking. Preview pauses and viewport reveals target without changing zoom.
- Inspector exposes existing reviewed batch recovery and single-region recognition. Evidence coverage percentage describes detected speech only, not accuracy or recall.
- Inspector refreshes stale selections when cue coverage changes. Existing source/lock checks and approval of recognized text remain in place.
- Manual gap scan reuses validated speech evidence from the same source signature; new gaps are still scanned with the existing two-pass VAD. UI retains earlier evidence. Filtered retry is skipped if its signal is entirely zero.
- Version and Portable executable name updated; no new dependencies.

Verification: 116 selected tests passed (including 6 RC245 tests), Python compileall succeeded. Full regression attempted but interrupted by tool time limit near 25%; no final JUnit summary, no full-pass claim. See selected and incomplete logs.

Limits: Linux/Python 3.13.5; GUI behavior checked by static wiring, not actual Windows Qt interaction. Synthetic PCM and mocked VAD/ASR only for new evidence/recovery tests. No real-model quality or timing benchmark. Adaptive acoustic source separation, separate VAD/Sherpa provenance, multi-speaker cue splitting and remaining RC243/RC244 acceptance items are not implemented in this release. This is a source candidate, not a fully accepted Windows or Portable build.
