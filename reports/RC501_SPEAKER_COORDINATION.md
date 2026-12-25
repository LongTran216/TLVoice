# RC501 – Speaker resource coordination (partial candidate)
Base RC500. No new models or dependencies.

- GUI acoustic identity review and CLI acoustic fusion now use the existing model scope before accessing Sherpa or loading embedding models. Empty GUI requests still return before admission. The scope releases idle TTS and obeys the existing CPU ceiling and process admission. CLI scope starts after manifest integrity checks.
- Built-in SpeechGate forwards the cancellation token to shared VAD cache. Lazy acoustic review gate, voice classification and local turn verification forward cancellation. One-argument custom detectors remain compatible; cancellation is checked before and after their call. Native model inference remains synchronous.
- Five new tests cover token forwarding, custom-gate cancellation, lazy gate cancellation, admission cleanup on missing model, and empty requests. Focused 37 passed; expanded 950 passed (includes older tests not counted in RC500).
- No change to ASR, TTS or translation algorithm or overlap separation. No full-suite, real model, GUI or Windows acceptance. No measured real-world speed/quality gain. The broader RC500 production scope remains open.
