# Platform Compatibility

## Verified scope

This release was validated on Windows x64 with Python and FPC, on both CPU and an NVIDIA CUDA GPU:

- **OS:** Windows x64.
- **Control Python:** Python 3.14.7, standard library plus vendored LingoFuse binding; Flask 3.1.3 for the HTTP Bridge.
- **Worker Python:** Python 3.12.10 in a dedicated virtual environment.
- **Worker packages:** qwen-asr 0.0.6, torch 2.10.0+cu126, transformers 4.57.6, numpy 2.5.5, soundfile 0.14.0, SciPy 1.18.1.
- **Models:** Qwen3-ASR-1.7B, 11 required runtime files, 4,703,055,389 bytes, verified with `scripts/download_models.py --check`.
- **CPU device:** `float32`; selftest passed, batch 3/3 passed.
- **CUDA device:** NVIDIA CUDA GPU with torch CUDA available; `float32` used for the recorded runs; selftest passed, Pascal CLI 10/10 passed, WebUI desktop/mobile passed, batch 3/3 passed.
- **Pascal compiler:** FPC 3.2.2 x86_64-win64 compiled `_1700_ZASR_Qwen3_ASR_CLI` and passed 10/10 checks. The source units are written to be Delphi-compatible, but a separate Delphi IDE build was not executed in this release.
- **WebUI and batch:** Python standard library control server and HTTP Bridge passed with the bundled English and Chinese samples and a 3-file multilingual batch.

## CPU support

CPU is fully supported and verified.

- The worker uses PyTorch `float32`.
- `device: auto` chooses CPU when CUDA is unavailable.
- Model load takes roughly 25 to 35 seconds in the validation environment; steady-state inference was faster than real time on the 7.18-second sample (RTF about 0.67).
- CPU batch results: 3/3 files, 20.03 seconds of audio in 15.16 seconds of inference (RTF 0.669 to 0.858).

## GPU support

CUDA is fully supported and verified in this release on NVIDIA hardware with a CUDA-enabled PyTorch wheel.

- The worker selects CUDA when `torch.cuda.is_available()` is true and `device` is `auto`, or when `ASR_DEVICE=cuda` is set.
- The default CUDA dtype is `bfloat16`. The validated runs used `ASR_DTYPE=float32` for broad compatibility; users on older GPUs can also choose `float16` or `float32` explicitly.
- CUDA results: selftest RTF 0.4884, Pascal CLI RTF 0.466, batch RTF 0.347 to 0.478.
- CUDA requires the matching NVIDIA driver and a CUDA PyTorch wheel in the worker environment. If `ASR_DEVICE=cuda` is forced without CUDA, the worker fails with a clear error rather than silently falling back to CPU.
- Other GPU vendors (ROCm, DirectML, Apple MPS) were not verified.

## Pascal compatibility

The client units in `clients/pascal/` are plain Object Pascal and avoid platform-specific modules beyond the LingoFuse import layer. They compile with FPC 3.2.2 in Delphi mode.

`ASR.ShellRunner.pas` is a local copy of the LingoFuse shell runner. It keeps the Delphi branch on `TPascalString.BuildWideChar` and adds an FPC-specific UTF-8 to UTF-16 conversion in `ASRBuildWideChar` (`UTF8Decode`), because FPC 3.2.2 reproduced `CreateProcess failed: 2` when UTF-8 bytes were copied directly into a UTF-16 command line. This fix is required for FPC builds on Windows.

No Delphi-only feature or FPC-only language extension was added to the shared client units or the CLI source beyond this conditional in `ASR.ShellRunner.pas`.

## Linux and macOS

The Python service, worker, downloader, WebUI proxy, and batch client are portable Python code, and Unix shell helpers (`scripts/run_selftest.sh`, `scripts/start_service.sh`, `demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh`) are included. Linux and macOS runtime behavior was not verified in this release. On Unix, provide `liblingofuse.so` and its dependent libraries in `deploy/`.

## Model and backend limits

- The repository contains one backend and one model: Qwen3-ASR-1.7B (`qwen3-asr-1.7b`).
- Qwen3-ASR returns a single transcript with punctuation. It does not provide Whisper-style word timestamps or a calibrated language probability; the service returns one full-duration segment and `language_probability: 0.0`.
- Emotion and audio-event fields are returned empty because Qwen3-ASR does not produce them.
- Qwen3-ASR supports 30 languages plus 22 Chinese dialects according to the model family documentation; the API exposes 30 language codes plus `auto`.
- Chinese transcription may use Traditional or Simplified characters depending on the audio and model behavior.
- CPU inference is slower than GPU but was faster than real time on the validation CPU for short clips. Cold model load dominates the first request.
- Long recordings are transcribed as one result; keep interactive demo clips short and split very long recordings into separate files if per-file progress is useful.