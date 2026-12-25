# RC22 — Local ASR context recovery
- Paraformer small 2024-03-09 supports Chinese and English according to Sherpa documentation; enable English in adapter. This model has no native timestamps.
- Retry an empty VAD region once with up to 200 ms neighboring context on each side, bounded by neighboring speech regions and the 30-second block. Preserve original VAD timestamps. This may recover empty decodes but is not a proven CER improvement and may introduce false positives.
- Change local ASR checkpoint configuration to invalidate old decoding results. Reject unknown engine/language combinations early. Update UI model tooltip.
- Targeted tests: 23 passed. Full suite timed out before final summary; not certified. No new dependency. Models and Windows/Qt not available for real inference/GUI acceptance. Cross-block speech splitting and other backlog items remain open.
- Source: https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-paraformer/paraformer-models.html
