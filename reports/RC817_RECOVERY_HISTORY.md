# RC817 – Comprehensive Recognition Intelligence
Based on RC816. Scope: recovery orchestration correctness, not new ASR inference policy. The start dialog now detects history before reopening incomplete stages, including stop-only and empty-only records. Reopened recovery retains pending timing state on checkpoint restore. Manual reset failures surface an error and prevent dispatch. Persistent resets remain separate atomic writes, not a transaction. Existing cache schemas, inference budgets, models and dependencies unchanged. No acoustic strategy changes or demonstrated speed/accuracy gain on real speech. Linux targeted tests use mocks/synthetic inputs; Windows/Qt/DPI and full suite not verified.

........................................................................ [ 69%]
................................                                         [100%]
104 passed in 3.02s
