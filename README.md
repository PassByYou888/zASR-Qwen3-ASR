# zASR-Qwen3-ASR

> **Z 系开源项目导航**：本项目属于 Z 系开源生态。项目入口 [zpascal.net/capabilities.html?cat=voice](https://zpascal.net/capabilities.html?cat=voice) · 能力与下载总览 [zpascal.net](https://zpascal.net/) · 桌面工作台 [Z-Studio](https://zpascal.net/zstudio.html) · 开源主页 [GitHub @PassByYou888](https://github.com/PassByYou888) · 问题反馈 [Issues](https://github.com/PassByYou888/zASR-Qwen3-ASR/issues)


**Standalone single-backend speech-to-text (ASR) project: Qwen3-ASR 1.7B through the `qwen-asr` Python package and PyTorch/Transformers, wrapped as a LingoFuse service with a Pascal client and CLI demo, a responsive WebUI and mobile web demo, and an audio-file batch transcription demo.**

zASR-Qwen3-ASR is the Qwen3-ASR entry in the zASR series. Each ASR backend is published as its own independent repository, and each repository loads one model backend offline from local weights. The naming rule is strict: `zTTS-<backend>` is used only for text-to-speech and `zASR-<backend>` is used only for speech-to-text.

This repository contains only the `qwen3-asr-1.7b` backend: `Qwen/Qwen3-ASR-1.7B`, executed locally through `qwen-asr` and PyTorch. It does not bundle other ASR engines. Model weights are not committed to Git; they are downloaded separately from the ModelScope mirror `PassByYou888/Qwen3-ASR-1.7B`, with the official Hugging Face repository `Qwen/Qwen3-ASR-1.7B` as the alternate source.

## Highlights

- **Single-model Python service:** `asr_lf_service.py` exposes LingoFuse App `ASR` on endpoint `ipc:asr` and registers one model, `qwen3-asr-1.7b`. The adapter lives in `src/zasr/workers/qwen3_asr.py`.
- **Multilingual recognition:** 30 languages plus automatic language detection (31 entries from `asr.list_languages`), including Chinese, English, Cantonese, Japanese, Korean, Arabic, French, German, Spanish, Portuguese, Russian, and more. The Qwen3-ASR 1.7B model family also documents 22 Chinese dialects.
- **CPU and CUDA support:** runs on CPU with PyTorch `float32` by default and on an NVIDIA CUDA GPU with `bfloat16` by default. Override with `ASR_DEVICE=cpu|cuda` and `ASR_DTYPE=float32|float16|bfloat16`. Both CPU and CUDA paths were executed and verified in this release; see `docs/DEPENDENCIES.md`.
- **Standalone model downloader:** `scripts/download_models.py` verifies the eleven required runtime model files and downloads them from ModelScope first, with Hugging Face as an alternate source. ModelScope uses the official SDK when available and a standard-library HTTPS fallback otherwise.
- **Pascal client and CLI demo (1700):** `clients/pascal/` contains the shared ASR client units; `demos/pascal/_1700_ZASR_Qwen3_ASR_CLI/zasr_demo_cli.lpr` is a one-backend 10-check self-test that builds with FPC 3.2.2 and is written to stay Delphi-compatible.
- **Responsive WebUI and mobile web demo (1701):** upload an audio clip or use a built-in sample from a desktop or mobile browser. Requests go through the LingoFuse HTTP Bridge (`POST /ASR/asr.transcribe`), then to the resident `ipc:asr` service.
- **Audio-file batch demo (1702):** transcribe one file or a folder of audio files and write `batch_report.json` and `batch_report.md`.
- **Native context prompt:** `asr.transcribe` accepts an optional `context` string (up to 2000 characters, `prompt` alias) and passes it to the Qwen3-ASR `context` argument. The response echoes `requested_context` and `requested_context_chars`.
- **Beginner-friendly defaults:** the service finds a working control Python automatically when `ASR_SERVICE_PYTHON` is not set, checks every required model file before reporting ready, and exposes clear error codes for unsupported languages, missing audio, and unknown models.

## Verified results in this release

- **Model verification:** `scripts/download_models.py --check` reports `ok: true`, all 11 required files present, total 4,703,055,389 bytes.
- **One-shot service self-test on CPU:** `ok: true`; the 7.18-second English sample was transcribed in 4.80 seconds (RTF 0.6685, device `cpu`, compute type `float32`). Evidence: `source-data/demo/selftest_cpu_20261223.json`.
- **One-shot service self-test on CUDA GPU:** `ok: true`; the same sample was transcribed in 3.507 seconds (RTF 0.4884, device `cuda`, compute type `float32`). Evidence: `source-data/demo/selftest_gpu_20261223.json`.
- **Pascal CLI on Windows x64 with CUDA GPU:** `RESULT: 10/10 PASS`, exit code 0. The English sample was transcribed in 3.35 seconds (RTF 0.466, device `cuda`). Evidence: `source-data/demo/_1700_ZASR_Qwen3_ASR_CLI_result_gpu.json` and `_1700_ZASR_Qwen3_ASR_CLI_run_gpu.log`.
- **Pascal CLI on Windows x64 CPU:** `RESULT: 10/10 PASS`, exit code 0 during the CPU verification run.
- **WebUI through the HTTP Bridge on CUDA GPU:** `/api/health` returned `ok: true`; the built-in English sample transcribed in 3.39 seconds (RTF 0.472) in the desktop screenshot run and 2.567 seconds (RTF 0.3575) in a warm API call; the Chinese sample transcribed in 1.56 seconds (RTF 0.277) in the mobile screenshot run. Screenshots are at the end of this README.
- **File-batch demo on CPU:** 3 of 3 multilingual MP3 files succeeded (English, Chinese, Japanese); 20.03 seconds of audio took 15.16 seconds of inference (RTF 0.669 to 0.858, wall 15.65 seconds). Evidence: `source-data/demo/batch_cpu_20261223.json`, `.md`, and `.log`.
- **File-batch demo on CUDA GPU:** 3 of 3 multilingual MP3 files succeeded; 20.03 seconds of audio took 8.31 seconds of inference (RTF 0.347 to 0.478, wall 8.93 seconds). Evidence: `source-data/demo/batch_gpu_20261223.json`, `.md`, and `.log`.

## CPU and GPU

- **CPU:** works out of the box with the packages in `requirements/model.txt`. The default compute type is `float32`. On the validation CPU, the 7.18-second English sample took about 4.8 seconds after the model was loaded (RTF about 0.67); the first call in a new process also pays the model load time of roughly 25 to 35 seconds. CPU RAM needs to hold the 4.70 GB model plus PyTorch working memory; 8 GB or more free RAM is recommended.
- **GPU:** install a CUDA-enabled PyTorch build (this release used `torch 2.10.0+cu126`) and make sure `torch.cuda.is_available()` is `True` in the worker environment. Leave `device` at `auto`, or force `ASR_DEVICE=cuda`. On the validation CUDA GPU the worker loaded the model with `float32` and reached RTF 0.35 to 0.49 across the tested samples. The built-in CUDA default dtype is `bfloat16`; if the GPU does not have fast native `bfloat16` (for example, older compute capabilities), set `ASR_DTYPE=float32` or `ASR_DTYPE=float16`. CUDA VRAM needs to hold the model plus inference activations; 8 GB or more free VRAM is recommended.
- **How to choose:** leave `device` at `auto`. It uses CUDA when `torch.cuda.is_available()` reports a CUDA device and otherwise uses CPU. If `ASR_DEVICE=cuda` is forced on a machine without CUDA, the worker stops with a clear error instead of silently falling back.
- **Important Qwen3-ASR output difference:** Qwen3-ASR returns a full transcript with punctuation but does not expose Whisper-style language probability or word/segment timestamps. The zASR response therefore keeps the common schema, reports `language_probability: 0.0`, and returns one segment covering the whole audio duration. The WebUI displays `n/a` for language confidence.

## Python dependencies

The project separates the light control process from the heavy worker environment. The control process and the worker use different Python installations by design.

1. **Control service and tools:** `asr_lf_service.py`, `src/zasr/`, the WebUI proxy, and the file-batch client use only the Python standard library plus the vendored `vendor/lingofuse` Python binding. Python 3.10 or newer is recommended; this release used Python 3.14.7 for the control process. No third-party packages are required for these components.
2. **Worker environment:** `src/zasr/workers/qwen3_asr.py` runs in a separate virtual environment at `<data-root>/envs/qwen3-asr`. Install `requirements/model.txt`: `qwen-asr>=0.0.1`, `torch>=2.2`, `transformers>=4.57`, `numpy>=1.24`, `soundfile>=0.12.1`, and `scipy>=1.10.0`. This release used Python 3.12.10, qwen-asr 0.0.6, torch 2.10.0+cu126, transformers 4.57.6, NumPy 2.5.5, soundfile 0.14.0, and SciPy 1.18.1. CPU inference works with a CPU-only PyTorch wheel; GPU inference requires a CUDA PyTorch wheel.
3. **HTTP Bridge and WebUI server:** the WebUI proxy uses only the standard library. `vendor/lingofuse/bridge.py` needs Flask, and the optional ModelScope SDK download path needs `modelscope`. Install `requirements/service.txt` into the control Python when you want the WebUI or SDK-assisted downloads: `flask>=3.0`, `requests>=2.31.0`, and optional `modelscope>=1.20.0`.

### Install the worker on Windows

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -m venv "$env:ASR_LAB_ROOT\envs\qwen3-asr"
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install -r requirements\model.txt
```

For CUDA, install a CUDA-enabled PyTorch build into the worker environment instead of the default PyPI wheel, for example by following the selector at https://pytorch.org/get-started/locally/ and installing the matching `torch` package before or after `requirements\model.txt`. Confirm CUDA with:

```powershell
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu')"
```

### Install the worker on Linux or macOS

```bash
export ASR_LAB_ROOT="<path-to-data-root>"
python3 -m venv "$ASR_LAB_ROOT/envs/qwen3-asr"
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install --upgrade pip
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install -r requirements/model.txt
```

The service resolves the worker interpreter from `config/service.json` (`${ASR_LAB_ROOT}/envs/qwen3-asr/Scripts/python.exe`) and falls back to the Linux path `${ASR_LAB_ROOT}/envs/qwen3-asr/bin/python` when the Windows path does not exist. Full dependency notes and troubleshooting are in `docs/DEPENDENCIES.md`.

## Model download and verification

- **Default ModelScope repository:** https://www.modelscope.cn/models/PassByYou888/Qwen3-ASR-1.7B
- **Alternate Hugging Face repository:** https://huggingface.co/Qwen/Qwen3-ASR-1.7B
- **Upstream model:** Qwen3-ASR-1.7B by the Alibaba Qwen team, https://github.com/QwenLM/Qwen3-ASR. Model license: Apache-2.0.
- **Runtime:** `qwen-asr` Python package on PyTorch and Transformers. Runtime license: Apache-2.0.
- **Required runtime files:** `chat_template.json`, `config.json`, `configuration.json`, `generation_config.json`, `merges.txt`, `model-00001-of-00002.safetensors`, `model-00002-of-00002.safetensors`, `model.safetensors.index.json`, `preprocessor_config.json`, `tokenizer_config.json`, and `vocab.json`. Total required size: 4,703,055,389 bytes.
- **Optional documentation files in the ModelScope repository:** `README.md`, `EVALUATION.md`, and `SHA256SUMS.txt`. They are not needed to run inference.
- **Download location:** `<data-root>/models/Qwen3-ASR-1.7B/`. Weights are never committed to Git.

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py                 # ModelScope first
python scripts\download_models.py --check         # verify local files only
python scripts\download_models.py --source huggingface
python scripts\download_models.py --target "<model-dir>" --check
```

Expected verification output: `ok: true`, all 11 required files marked `ok: true`, `total_bytes` equal to 4703055389. The downloader skips complete files, resumes through a `.part` file, and verifies presence plus minimum sizes for the large weight shards and tokenizer files. See `docs/MODELS.md`.

## Quick start (Windows x64)

### 1. Prepare the data root and model

```powershell
cd <repository>
$env:ASR_LAB_ROOT = (Join-Path (Get-Location) 'data')
python scripts\download_models.py --check
```

If the check fails, run `python scripts\download_models.py` without `--check`. The data root holds three subfolders: `envs\qwen3-asr` (worker interpreter), `models\Qwen3-ASR-1.7B` (weights), and `out` (service scratch output).

### 2. Install the worker and bridge dependencies

```powershell
python -m venv "$env:ASR_LAB_ROOT\envs\qwen3-asr"
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install -r requirements\model.txt
python -m pip install -r requirements\service.txt
```

### 3. Run the one-shot self-test

```powershell
$env:ASR_DEVICE = 'cpu'
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

For GPU:

```powershell
$env:ASR_DEVICE = 'cuda'
$env:ASR_DTYPE = 'float32'   # use the fastest dtype for your GPU; float32 is safe on older GPUs
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

Or use the helper:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_selftest.ps1 -LabRoot $env:ASR_LAB_ROOT -Audio samples\en.mp3 -Language en -Device cpu
```

A successful run prints JSON with `"ok": true` and the transcript. The first call loads the model (roughly 25 to 35 seconds on the validation machines), so allow up to 300 seconds on slower machines.

### 4. Start the resident service

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -Stop
```

If the LingoFuse native DLLs are not in `deploy\`, run `scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"` first. Native DLLs and executables are not stored in Git.

### 5. Build and run the Pascal CLI demo

```powershell
Pascal Make alternative: `pmmake demos\pascal\pmmake.pms --build --mode=Release` generates/corrects the `.lpi` project and builds via lazbuild (Z core units must be on the global FPC path; the executable name follows the `.lpr` base name).

powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<path-to-Z.Core.pas-folder>" `
  -LingoFusePascalDir "<path-to-lingofuse-import-folder>"
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --auto
```

The build copies the four LingoFuse runtime DLLs from `deploy\` beside the executable. `--auto` starts the service, runs ten checks, and stops the service. Add `--keep-service` to leave a resident service running. Use `--transcribe --audio=<path> --language=<code>` for a single custom transcription. Run `--help` or see `docs/DEMOS.md` for all options.

### 6. Run the WebUI and mobile web demo

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1
# local: http://127.0.0.1:8092/     phone on the same LAN: http://<host-ip>:8092/
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 -Stop
```

The script starts three components: `asr_lf_service.py` on `ipc:asr`, the LingoFuse HTTP Bridge on `127.0.0.1:8082`, and the WebUI proxy on port 8092. Opening `/?demo=en` runs the built-in English sample automatically; `/?demo=zh` runs the Chinese sample.

### 7. Run the audio-file batch demo

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py --input samples --out-dir out_batch --language auto
```

The batch demo needs the HTTP Bridge at `127.0.0.1:8082` (started by the WebUI script) or a custom `--bridge` URL. It accepts one audio file or a folder and writes a JSON report and a Markdown report.

## Quick start (Linux / macOS)

The Python service, worker, downloader, WebUI proxy, and batch client are portable. Shell helpers are included:

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
python3 scripts/download_models.py
# Create the worker environment at $ASR_LAB_ROOT/envs/qwen3-asr first.
# Copy liblingofuse.so and its dependent libraries into deploy/ first.
bash scripts/run_selftest.sh --audio samples/en.mp3 --language auto
bash scripts/start_service.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh --stop
```

Linux and macOS runtime behavior was not verified in this release. See `PLATFORM_COMPATIBILITY.md` for the exact tested scope.

## Architecture

```mermaid
flowchart LR
  P["Pascal CLI 1700"] -->|"LingoFuse ipc:asr (App ASR)"| S["asr_lf_service.py (Python control process)"]
  W["WebUI 1701 (desktop / mobile browser)"] --> H["serve_web_demo.py :8092"]
  F["File Batch 1702 (transcribe_files.py)"] -->|"POST /ASR/asr.transcribe"| B["LingoFuse HTTP Bridge :8082"]
  H -->|"POST /ASR/asr.transcribe"| B
  B --> S
  S --> C["worker qwen3_asr.py (envs/qwen3-asr + qwen-asr + PyTorch, CPU float32 / CUDA bfloat16 default)"]
  C --> D["models/Qwen3-ASR-1.7B (11 runtime files, 4.70 GB)"]
  C --> O["UTF-8 JSON transcript, language, single-span timing, device, RTF"]
```

## Repository layout

- `asr_lf_service.py`: service entry point (`--info`, `--models`, `--selftest --audio`, resident service).
- `src/zasr/`: service config, protocol, worker manager, LingoFuse transport, and the single worker `workers/qwen3_asr.py`.
- `config/service.json`: service config for `qwen3-asr-1.7b`; `device` is `auto`, `dtype` is `auto`, `max_new_tokens` is 512, `max_inference_batch_size` is 1, and the language list contains 30 languages plus `auto`.
- `download_models.py`, `scripts/download_models.py`: model downloader and verifier.
- `requirements/model.txt`: worker dependencies. `requirements/service.txt`: HTTP Bridge and optional downloader helpers.
- `vendor/lingofuse/`: vendored LingoFuse Python binding and HTTP Bridge (MIT).
- `clients/pascal/`: Pascal client units (`ASR.Types.pas`, `ASR.Json.pas`, `ASR.Protocol.pas`, `ASR.Client.pas`, `ASR.Service.Manager.pas`, `ASR.ShellRunner.pas`, plus LingoFuse bindings). `ASR.ShellRunner.pas` is a local FPC-compatible copy of the LingoFuse shell runner with a UTF-8 to UTF-16 command-line fix.
- `demos/pascal/_1700_ZASR_Qwen3_ASR_CLI/`: Pascal CLI demo source; build output goes to `demos/pascal/Binary/` and is ignored by Git.
- `demos/web/_1701_ZASR_Qwen3_ASR_WebUI/`: responsive WebUI and mobile web demo (`index.html`, `serve_web_demo.py`, Windows and Unix launch scripts).
- `demos/file_batch/_1702_ZASR_Qwen3_ASR_FileReader/`: audio-file batch transcription demo (`transcribe_files.py`).
- `demos/screenshots/`: real-run JPG screenshots embedded at the end of this README.
- `samples/`: built-in English (`en.mp3`) and Chinese (`zh.mp3`) audio samples.
- `source-data/demo/`: sanitized real-run evidence for CPU/GPU checks, batch reports, and model verification.
- `scripts/`: model download, runtime fetch, service start, self-test, Pascal build, and Unix shell helpers.
- `docs/`: dependency, model, demo, build/run, and API documentation.
- `LICENSES/`, `THIRD_PARTY_NOTICES.md`, `LICENSE`: licenses and third-party notices.

## Service behavior and limits

- **LingoFuse API:** `asr.info`, `asr.health`, `asr.list_models`, `asr.list_languages`, `asr.transcribe`, `asr.ping`, `asr.bye`, and `asr.shutdown`. Full request and response fields are in `docs/API.md`.
- **Context prompt:** `asr.transcribe` accepts `context` (or its alias `prompt`), trimmed and truncated to 2000 characters, and forwards it to Qwen3-ASR. The response echoes `requested_context` and `requested_context_chars`.
- **Accepted audio:** WAV, MP3, FLAC, OGG, and other formats supported by `libsndfile` are decoded locally by `soundfile`; `scipy` resamples to 16 kHz mono. AAC, M4A, WMA, and WebM are accepted by the control service's extension check but are not guaranteed to decode unless a suitable backend is installed. WAV at 16 kHz mono is the safest input.
- **Audio size:** the service accepts files up to 256 MB; the WebUI upload proxy accepts up to 128 MB.
- **Long audio:** Qwen3-ASR loads a long clip and decodes it in chunks internally; the service returns one transcript and a single segment span covering the file duration. For interactive demos, keep clips short (tens of seconds) so the browser waits only a few seconds.
- **Language:** pass `language: "auto"` for automatic detection, or one of the 30 language codes listed by `asr.list_languages`. A wrong forced language can degrade accuracy. Qwen may output Chinese in Traditional or Simplified script depending on the audio and model behavior; that is expected.
- **ITN flag:** `use_itn` is accepted for API compatibility with other zASR backends. Qwen3-ASR produces punctuated text directly, so the flag does not change decoding; it is echoed in the response.
- **Emotion and event fields:** returned as empty strings because Qwen3-ASR does not produce emotion or audio-event tags. `language_probability` is `0.0` because Qwen3-ASR does not return a calibrated probability; the WebUI shows `n/a`.
- **Network:** transcription is fully offline after weights are installed. The downloader and WebUI server use localhost only unless the user opens the WebUI to the LAN for a phone demo.

## Documentation

- `docs/DEPENDENCIES.md`: Python versions, package lists, CPU and CUDA setup, and troubleshooting.
- `docs/MODELS.md`: model repository, files, sizes, download, verification, and license.
- `docs/DEMOS.md`: startup and verification for demos 1700, 1701, and 1702.
- `docs/BUILD_AND_RUN.md`: building from scratch, starting the service, and compiling the Pascal demo.
- `docs/API.md`: LingoFuse API, error codes, and HTTP Bridge/WebUI routes.
- `PLATFORM_COMPATIBILITY.md`: verified platform and compiler scope.
- `demos/pascal/LEDGER.md`: demo numbering and ownership ledger.

## License

- Original code and documentation in this repository: Apache-2.0, see `LICENSE`.
- Third-party source, model weights, and dependency licenses: see `THIRD_PARTY_NOTICES.md` and `LICENSES/`.
- Model weights: Apache-2.0; qwen-asr runtime: Apache-2.0; PyTorch: BSD-3-Clause; Transformers: Apache-2.0; LingoFuse: MIT; Flask: BSD-3-Clause.

## Demo screenshots

### 1700 · Pascal CLI (`10/10 PASS`, CUDA)

![Pascal CLI 10/10 PASS](demos/screenshots/1700_pascal_cli.jpg)

### 1701 · WebUI desktop (LingoFuse HTTP Bridge -> ipc:asr, CUDA)

![WebUI desktop](demos/screenshots/1701_webui_desktop.jpg)

### 1701 · WebUI narrow / mobile layout

![WebUI mobile](demos/screenshots/1701_webui_mobile.jpg)

### 1702 · Audio-file batch transcription demo (3/3 multilingual files, CUDA)

![File batch demo](demos/screenshots/1702_file_batch.jpg)

## 授权与法律风险自评清单

> 本清单为工程自评，不构成法律意见，也不构成权利无瑕疵担保；使用或分发前请阅读根 `LICENSE`、`THIRD_PARTY_NOTICES.md` 与 `LICENSES/`。

- **根许可**：Apache-2.0（见根目录 `LICENSE`）；第三方组件保留其原许可。
- **源码再分发**：保留根 `LICENSE`、版权声明、源文件头归属与第三方许可提示；修改第三方文件须保留原声明并注明修改。
- **二进制与模型分发**：随包附带本仓库的许可与第三方声明；若 Release 附件包含第三方库/模型，按上游要求附带其许可全文与归属。
- **商业/闭源分发**：核对根许可与全部第三方许可的署名、源代码提供、专利及再分发义务。
- **专利与标准**：如涉及编解码、算法、模型或行业标准，仓库许可不授予专利许可，商业分发前自行做 FTO/专利评估。
- **无担保**：软件按“现状”提供，不附带适销性、特定用途适用性或不侵权担保，使用风险自担。
- **结论**：如不能接受上述任一残余风险，请先替换相关组件、取得授权或停止使用/分发。

<!-- ZMODELS:START -->
## 可用大模型（ModelScope PassByYou888）

本项目的本地大模型由 [PassByYou888](https://www.modelscope.cn/organization/PassByYou888) 托管在 ModelScope，共 9 个适用模型；每个模型在本项目中的作用、原始发源地（上游）、许可与下载命令见 [MODELS.md](MODELS.md)，网站存档见 [zpascal.net/models.html](https://zpascal.net/models.html)。

适用模型：`campplus-3dspeaker-16k`、`frcrn-ans-cirm-16k`、`emotion2vec-plus-large`、`zipformer-audio-tagging`、`dolphin-cn-dialect-base`、`dolphin-small`、`tele-speech-asr1.0-base`、`seaco-paraformer-large`、`belle-whisper-large-v3-turbo-zh-ct2`
<!-- ZMODELS:END -->
