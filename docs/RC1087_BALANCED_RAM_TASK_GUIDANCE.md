# RC1087 – Task Guidance & Balanced TTS Memory

## User-facing task guidance

The Task Center now explains the selected history row with:
- what the recorded state means;
- the next safe action;
- the existing output/publication note.

The explanation is advisory and deliberately does not create a generic "rerun" action. GUI audit rows are not replayable checkpoints. A paused TTS task caused by `TTSMemoryPause` is identified from the stored exception class and directs the user to free RAM and resume from the originating TTS workflow/checkpoint. Other paused/failed rows direct the user to the originating feature and its logs.

## Balanced TTS policy (quality-preserving)

The source uses `VieNeuEngine` with `Vieneu(backend="onnx", device="cpu", threads=...)`. The long-form pipeline synthesizes bounded text chunks, commits each WAV chunk and records a resumable manifest/checkpoint. `MODEL_LOCK` serializes model access and CPU threads are selected through the existing resource budget.

This patch does **not** change voice model, precision, sample rate, chunk boundaries, speed, loudness, or audio post-processing. It does not force GPU TTS or reduce output quality to save RAM.

Existing memory admission remains intentionally conservative:
- model already loaded: 768 MiB available-RAM floor;
- cold model load: 2048 MiB available-RAM floor;
- below the floor: pause safely rather than repeatedly reload the model or risk an out-of-memory crash.

The Task Center resource tooltip now explains the TTS backend and the active RAM policy. The visible resource line identifies TTS as ONNX/CPU and sequential.

## Verification

Focused automated tests cover status guidance, audit history semantics, memory-policy text, TTS checkpoint resume, idle model release, and long-form chunk processing. Hardware-specific latency and peak RAM still need to be measured on the target laptop with the user's actual voice/model and input text.
