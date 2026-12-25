# RC724 – Unified Smart Workspace
- Based on RC723. Changes limited to subtitle completion workspace.
- Linked translated subtitles: hide full/deep lexical verification and automatic mixed/pipeline actions that invoke it; preserve manual recovery, timing, review/cancel and audit where available. This is a conservative UI policy, not a change to ASR.
- When a pending mixed session cannot continue and has reviewable proposals, recommend review rather than unrelated work. No automatic cancellation or export.
- Surface review/cancel outside the nested task menu; each remains present once, including when one is the primary action.
- 117 selected regression tests passed (see log), including 3 new tests. Python syntax checked. No Qt runtime in test environment; visual layout and Windows DPI not verified. No model benchmark or full suite acceptance. No new dependencies/models.
