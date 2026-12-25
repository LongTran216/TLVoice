# RC544 – Compact Speaker Workspace

Base: RC543. Scope: speaker UI consolidation based on user screenshots. No inference engine changes, new dependencies or model downloads.

## Changes
- Main: remove duplicate title, hide single-choice Sherpa backend (retain existing worker contract), compact number field, combine report with primary actions. Keep retry only in gender mode. Existing presets remain explicit; deep preset opens review only.
- Review: primary unified review plus method menu (auto acoustic, selected acoustic, visual-only, context). These routes are distinct and remain opt-in; no automatic model runs or relabeling.
- Cast: remove nested full-width group boxes and separate advanced disclosure. Keep search, filter, table, short summary and two compact action strips. Auto-bind, approve, management menu; listen menu, next cue. Management menu retains rename/merge, restore, lock/unlock, enroll/review voice profile, refresh role table, rescan voice library. The last two are distinct; rescan updates table via existing callback.
- Listen and next cue disabled without a visible selected role. Restore selected visible role by label after refresh; don't select a different identity based on old row index.
- Buttons use recognition secondary styling and existing narrow-width reflow; retain busy parent containers and cancellation.

## Verification
33 existing targeted tests passed (RC521–523, RC32, RC541–543); 6 new source/selection tests passed. Extended regression 1174 passed, 2 skipped. Includes RC4xx–RC5xx and RC32 / speaker132. Prior RC521 source-contract test updated to accept equivalent menu wiring. Python compileall passed. No PySide6 in runner; visual rendering, DPI and Windows runtime not verified. No model or real-video benchmark performed. Risk-adaptive selection and automatic multimodal labeling remain pending. See RC544_TESTS.txt.
