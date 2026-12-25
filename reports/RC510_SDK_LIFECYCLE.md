# RC510 – Native Voice Lifecycle

Based on RC509. The pinned VieNeu 3.8.5 source (https://raw.githubusercontent.com/pnnbao97/VieNeu-TTS/v3.8.5/src/vieneu/v3turbo.py) already implements a 32-entry content-based LRU reference cache keyed on audio digest, denoise and reference-code settings. Do not duplicate it or claim new enrollment acceleration. Existing infer(ref_audio=...) is preserved. The SDK still reads reference content to compute its digest.

All tracked idle releases, memory-pressure releases and explicit production releases now detach SDK and clear tracked thread/inventory state, then invoke public close() if available, under the model lock. Close errors are logged; no retry or guaranteed native RAM reclamation is claimed. Existing older SDKs/test doubles lacking close() retain reference-drop behavior. No model or dependencies added.

`BENCHMARK_TTS.bat --reference "D:\voice\sample.wav" --repeats 5 --warmup` warms the model with a preset before timed clone calls; without --warmup first timed call includes model initialization. The measured first and later calls also include text generation, validation and save; they do not isolate encoding time. No real-model or Windows GUI benchmark performed here. Four new regression tests; expanded suite 1071 passed. Engine source itself unchanged, preserving RC509 checkpoint identity where based on engine source.
