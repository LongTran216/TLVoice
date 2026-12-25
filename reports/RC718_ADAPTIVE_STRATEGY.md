# RC718 – Adaptive Strategy Intelligence

Base: RC717. Extend existing advisory acoustic ranking to deep recovery only when multiple affordable groups compete for limited primary decode budget. Balanced mode also avoids ranking unaffordable groups. Groups that cannot fit remain queued and explicitly deferred; no acoustic classification is treated as proof of silence. No new model, dependencies, or decode budget. Cached context processing remains ahead of ranking. Raw retries and projection validation unchanged.

Synthetic PCM integration case: 500 ms out-of-band target followed by 500 ms in-band target, one allowed decode. RC718 selects the second target, mock decoder returns one cue, 500 ms remains unresolved. This tests scheduling, not ASR accuracy. Tests also cover sufficient/zero budget and a single affordable group.

Regression: 167 passed in 5.18 s, see rc718_regression.log. Initial extended run exposed RC650 mock missing model and source-language fields required since RC715; updated fixture with explicit Whisper small/zh, preserving action and stale-source assertions. No production UI change.

Limitations: Linux Python 3.13.5; no real model or Windows GUI benchmark, not full-suite acceptance. Acoustic ranking incurs bounded PCM sampling when necessary; quality gains on real speech are unverified. Source package only.
