# RC894 – Adaptive Raw Recovery Director

- In explicit deep recovery, project valid raw PCM cached evidence before admitting new raw decodes. Revalidate each residual against actual PCM and current proposals.
- Rank competing affordable raw contexts using the existing bounded spectral policy only when budgets force a choice; preserve the four-call / 30-second raw ceiling and shared decode budget.
- Preserve the enhanced-to-raw fallback and distinct-view gate. No added model, no extra full PCM buffer.
- Report both actionable residuals (100 ms threshold) and exact proposal coverage over original targets (1 ms threshold), separated by primary and raw stages. Coverage is not recognition accuracy.
- Surface coverage and ranking in the recovery review summary.
- Tests: 240 selected passed, including three new RC894 cases. Linux synthetic PCM/mock ASR; no actual model speed, RAM, WER, Windows or Qt certification.
- Scope limitation: no generalized strategy switch beyond existing enhanced/raw routes, no new ASR/VAD/CTC orchestration, no PA4 thumbnail/timeline/waveform/fullscreen changes. RC893 UI preserved.
