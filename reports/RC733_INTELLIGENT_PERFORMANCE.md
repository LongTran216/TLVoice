# RC733 – Intelligent Performance Director

Base: RC732. Existing ResourceHistory.adapt_cpu retains its pressure-only scope, matching task/profile/memory tier and requiring at least three historical observations. When multiple lower ceilings have enough observed headroom, preserve highest-safe preference unless a lower setting's historical maximum duration is at most 80% of the highest-safe setting's minimum. Choose the lowest maximum duration among qualifying candidates, breaking ties toward more threads. Audit selection_policy. No additional AI model, dependency or scheduler.

Controlled test: 4 threads unsafe; safe 3 threads observed 10–12 s, 2 threads 6–8 s, 1 thread 5–7 s. RC732 selects 3, RC733 selects 1. These are seeded observations, not measured runtime or comparable workloads. No claim of speedup. Overlapping histories, insufficient evidence, unsafe settings and already safe admission do not trigger timing-driven reduction. Threshold 20% is a conservative heuristic, not calibrated. History is not workload-matched and can select a slower configuration in practice. No change to the critical memory rejection rule or existing model lock.

Validation: 226 tests passed in 10.14 s (RC700–733 selected test files plus RC231/261/571/493), including four new cases. Linux environment, not Windows acceptance, no actual model performance benchmark. Source-only archive.
