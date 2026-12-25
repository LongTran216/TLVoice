# RC685 – Intelligent Subtitle Resolution Director
Based on RC684. Routes recommendations using current evidence and available actions.
Incomplete mixed collection recommends continuation; completed collection with proposals recommends review; completed empty collection recommends closing, not rerunning.
Gap recovery prefers existing mixed automatic queue except for boundary timing hints. Existing timing evidence with unresolved acoustic warnings routes to manual audit if no actionable timing/content plan remains.
No automatic export or edits. No new model. Does not implement a new unattended retry loop or durable history across closed sessions.
Tests: 30 selected tests passed (RC680–685), 0.74s. Python environment only; no Windows GUI or actual ASR inference benchmark. Container unavailable; Python alternative used.
