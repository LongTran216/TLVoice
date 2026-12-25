# RC186 validation
- Selected regression: 158 passed, 22.37s; includes RC161–169, RC173–185, pipeline integrity and 7 RC186 cases (3 parameterized signal comparisons, cache repair, source mutation, checkpoint conflict, cancellation).
- Initial run: 94 passed, 1 failed in worker source-change guard because database not initialized; initialized DB and reran broader group successfully.
- Full suite not completed: attempted separate session, unavailable in execution environment. No full-suite result asserted.
- Signal benchmark: reports/rc186/signal-benchmark.json, synthetic PCM WAV, 5 repeats each, same peak and invalid count.
- No real VieNeu/Whisper/Sherpa inference, Windows GUI, Portable build or native inference throughput validation. No new dependency or default experiment activation.
