# RC706 – Intelligent Resource Director

Base: RC705. Existing GUI admission, resource history, native model leases and task-local CPU ceilings are reused; no additional model or dependency.

- After historical low-headroom warning, existing idle-model reclamation runs and the plan is sampled again. Only if the resulting forecast still indicates low headroom does the director search lower thread ceilings, highest first.
- A candidate must have at least three valid historical samples for the same task kind, profile, thread ceiling and memory tier, and measured maximum available-RAM drop plus 1 GiB must fit current available RAM. No blind downgrade, increase, rejection, or profile switch based on history. Unknown telemetry does not authorize adaptation.
- Selected ceiling feeds the existing task_cpu_ceiling scope and checkpoint; the execution report includes original and selected forecasts under resource_adaptation. Existing nested ceilings remain bounded.
- Historical observations are not matched by input size or model; forecasts are advisory, not guarantees. Not all native libraries honor thread hints. Cold start without adequate history uses existing policy. Model lifecycle and queue behavior are retained, not redesigned. No measured ASR speed or RAM improvement is claimed.

Validation: 120 passed across 17 selected test files, including six RC706 tests and RC704/705, resource admission, model leases and forecast regression. Linux test environment; Windows GUI/DPI, native model benchmarks and full suite not run.
