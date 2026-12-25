# RC35 — shell and workspace edge review

Compared actual main.py layouts in RC31, RC32 and RC34. RC31 had no recognition width cap; RC32 introduced 860 px and centered stretches; RC34 increased it to 1200 px but retained both side stretches and 12 px page gutters. Shell margins were 9/7/9/6 with 6 px spacing throughout. Tasks also used a 1200 px cap. Legacy QSS retained a framed tab pane and negative top offset. These are code-level causes of inconsistent content edges, not proof of a native Windows clipping cause.

RC35: uniform 8 logical-pixel shell margin/spacing and splitter handle; remove width caps and centering stretches in recognition/tasks; remove their duplicate outer page margins; explicitly flatten stacked/scroll page frames and tab pane chrome for all themes. Keep internal card padding, timeline geometry, existing graphite palette, business handlers and native window geometry guard. Do not change model/runtime dependencies. Other pages still retain their purpose-specific inner layouts; not a complete visual redesign.

Acceptance: 14 targeted tests passed (source contracts, pure geometry, palette); compileall passed. Extended VERIFY_WORKSPACE to compare real shell-child rectangles and recognition content to viewport width. PySide6 missing here, so new native checks cannot be executed; Windows frame/DPI clipping not confirmed resolved. VERIFY_DPI remains required. Earlier full-regression log RC34 in this runtime is incomplete (last visible 72%, not a confirmed 90% or final pass).

Final full regression: 802 passed, 1 skipped in 41.92s, exit 0 (Linux). The Qt verifier is separate and unexecuted.
