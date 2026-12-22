# Models

zASR-Qwen3-ASR contains exactly one speech-recognition backend: Qwen3-ASR-1.7B, served by the `qwen3-asr-1.7b` model id through the `qwen-asr` Python package.

## Upstream and download sources

- **Upstream project:** Qwen3-ASR, Alibaba Qwen team, https://github.com/QwenLM/Qwen3-ASR
- **Upstream model:** `Qwen/Qwen3-ASR-1.7B`, https://huggingface.co/Qwen/Qwen3-ASR-1.7B
- **Default download mirror:** https://www.modelscope.cn/models/PassByYou888/Qwen3-ASR-1.7B
- **Inference runtime:** `qwen-asr` on PyTorch and Transformers. The repository was tested with qwen-asr 0.0.6, torch 2.10.0+cu126, and transformers 4.57.6.
- **Model family capabilities:** multilingual speech recognition for 30 languages and 22 Chinese dialects, with automatic language detection and punctuated output.
- **Model license:** Apache-2.0. A copy is in `LICENSES/Qwen3-ASR-1.7B-Apache-2.0.txt`.
- **Runtime license:** Apache-2.0. A copy is in `LICENSES/qwen3-asr-Apache-2.0.txt`.

## Required runtime files

The worker checks every required file before loading the model. All files must live in one directory, by default `<data-root>/models/Qwen3-ASR-1.7B/`.

- `chat_template.json`: 1,161 bytes.
- `config.json`: 6,194 bytes.
- `configuration.json`: 56 bytes.
- `generation_config.json`: 142 bytes.
- `merges.txt`: 1,671,853 bytes.
- `model-00001-of-00002.safetensors`: 4,220,320,824 bytes. First weight shard.
- `model-00002-of-00002.safetensors`: 478,200,688 bytes. Second weight shard.
- `model.safetensors.index.json`: 64,821 bytes. Shard index.
- `preprocessor_config.json`: 330 bytes.
- `tokenizer_config.json`: 12,487 bytes.
- `vocab.json`: 2,776,833 bytes.

Total required runtime size: **4,703,055,389 bytes**. Weights are never committed to Git.

The ModelScope repository also carries `README.md`, `EVALUATION.md`, and `SHA256SUMS.txt`. These are documentation and checksum aids, not runtime requirements; `scripts/download_models.py` treats `README.md` as optional.

## Recommended directory layout

```text
<data-root>/
  envs/
    qwen3-asr/                  worker virtual environment
  models/
    Qwen3-ASR-1.7B/             the 11 required runtime files
  out/                          service scratch output
```

`ASR_LAB_ROOT` points at `<data-root>`. The model directory can be overridden with `--target` in the downloader or with `model_dir` in `config/service.json`.

## Download and verify

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py --check
python scripts\download_models.py
python scripts\download_models.py --source huggingface
python scripts\download_models.py --target "<model-dir>" --check
```

Downloader behavior:

- Default source is ModelScope `PassByYou888/Qwen3-ASR-1.7B`, revision `master`.
- `--source huggingface` uses `Qwen/Qwen3-ASR-1.7B`, revision `main`, over HTTPS.
- `--repo` and `--revision` override the repository id and branch/tag.
- `--target` selects another local model directory.
- `--check` verifies local files only and does not download.
- `--force` removes an existing target directory before downloading.
- Complete files are skipped; partial files resume through a `.part` file.
- Verification checks presence and minimum sizes for the large shards and tokenizer files. It does not verify a cryptographic hash; the optional `SHA256SUMS.txt` from the upstream repository can be used for manual checksum verification.
- Expected `--check` result: `"ok": true`, all 11 files marked `"ok": true`, and `"total_bytes": 4703055389`.

## How the worker loads the model

`src/zasr/workers/qwen3_asr.py` imports `qwen_asr.Qwen3ASRModel` and loads the local directory with:

```python
Qwen3ASRModel.from_pretrained(
    model_dir,
    dtype=dtype,
    device_map=device_map,
    low_cpu_mem_usage=True,
    max_inference_batch_size=1,
    max_new_tokens=512,
)
```

Device and dtype resolution:

- **CPU:** `device_map="cpu"`, default dtype `float32`.
- **CUDA:** `device_map="cuda:0"`, default dtype `bfloat16`.
- Overrides: `ASR_DEVICE=cpu|cuda`, `ASR_DTYPE=float32|float16|bfloat16`.
- `max_new_tokens` defaults to 512 and can be changed with `ASR_MAX_NEW_TOKENS`.
- `max_inference_batch_size` defaults to 1 and can be changed with `ASR_MAX_BATCH`.

The model is loaded once per worker process and reused for all `asr.transcribe` calls until the service shuts down. The first request therefore includes model load time; later requests reuse the resident worker.

## Audio preprocessing and output mapping

- Audio is decoded with `soundfile` (`libsndfile`); `torchaudio` is an optional fallback for extra formats.
- Multi-channel audio is mixed to mono.
- Audio is resampled to 16 kHz with `scipy.signal.resample_poly`.
- The worker calls `model.transcribe(audio=(samples, 16000), language=..., context="", return_time_stamps=False)`.
- Language codes are mapped from zASR's 30 short codes to Qwen language names (`zh -> Chinese`, `en -> English`, and so on). Qwen's detected language names are mapped back to short codes.
- Qwen3-ASR returns a transcript string and a detected language name. It does not return Whisper-style segment timestamps or a calibrated language probability. The worker returns the transcript, maps the language, sets `language_probability` to `0.0`, and emits one segment covering the whole audio duration.
- `use_itn` is accepted for API compatibility and echoed in the response; Qwen3-ASR already emits punctuated text.
- `emotion` and `event` are returned as empty strings.

## Language support

The service exposes 31 entries from `asr.list_languages`: `auto` plus 30 language codes.

`auto`, `zh`, `en`, `yue`, `ar`, `de`, `fr`, `es`, `pt`, `id`, `it`, `ko`, `ru`, `th`, `vi`, `ja`, `tr`, `hi`, `ms`, `nl`, `sv`, `da`, `fi`, `pl`, `cs`, `tl`, `fa`, `el`, `ro`, `hu`, `mk`.

Use `auto` when unsure; forced language hints can improve or degrade accuracy depending on the clip. Chinese output may appear in Traditional or Simplified characters depending on the audio and model behavior; this is a model output trait, not an encoding error.

## Licenses

- Qwen3-ASR-1.7B model weights: Apache-2.0, Alibaba Qwen team.
- Qwen3-ASR runtime (`qwen-asr` Python package): Apache-2.0.
- PyTorch: BSD-3-Clause.
- Transformers: Apache-2.0.
- NumPy: BSD-3-Clause.
- soundfile: BSD-3-Clause.
- SciPy: BSD-3-Clause.
- LingoFuse: MIT, https://github.com/PassByYou888/LingoFuse

See `THIRD_PARTY_NOTICES.md` and `LICENSES/` for the repository copies and notes.