# RC1072 lazy service probe
Balanced review probes only on the first uncached inference, after budget and cancellation checks. Deep review retains eager probe. Two regression tests cover positive budget with no evidence and one probe across multiple requests. Focused suite: 28 passed. RC1072 suite printed 100% but timed out before exit; not certified. No Windows/model benchmark.
