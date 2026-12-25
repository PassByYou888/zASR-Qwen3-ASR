# Build and Run

> **Z core units are bundled**: the complete Z core Pascal source copy ships in `demos\pascal\zcore`; `-ZCoreDir` / `Z_CORE_DIR` defaults to that folder, so no external Z core path is required.


This guide covers a clean setup on Windows x64, the commands for starting and stopping the service, and the FPC build for the Pascal demo. Linux and macOS commands are included where portable; runtime verification in this release was done on Windows x64 for the service, FPC Pascal demo, WebUI, and batch demo.

## Requirements

- Windows x64 for the verified demos. The Python service, worker, downloader, WebUI proxy, and batch client are portable Python code.
- Python 3.10+ for the control process. Verified with Python 3.14.7.
- Python 3.12 recommended for the worker environment. Verified with Python 3.12.10.
- An NVIDIA CUDA GPU and CUDA-enabled PyTorch for GPU mode. CPU mode needs no NVIDIA software.
- Free disk space: about 5 GB for model weights plus about 8 GB for the worker virtual environment (PyTorch and dependencies).
- Free RAM: 8 GB or more recommended for CPU mode; 8 GB or more free VRAM recommended for GPU mode.
- FPC 3.2.2 or newer for the Pascal CLI demo. Delphi-compatible Pascal source is used, but only FPC was executed in this release.
- LingoFuse native runtime DLLs in `deploy\` for the resident service and Pascal demo.

## Clean setup on Windows

### 1. Set the data root

```powershell
cd <repository>
$env:ASR_LAB_ROOT = (Join-Path (Get-Location) 'data')
New-Item -ItemType Directory -Force -Path $env:ASR_LAB_ROOT | Out-Null
```

The data root will contain:

- `envs\qwen3-asr`: worker virtual environment.
- `models\Qwen3-ASR-1.7B`: model weights.
- `out`: service scratch output.

### 2. Create the worker environment

```powershell
python -m venv "$env:ASR_LAB_ROOT\envs\qwen3-asr"
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install -r requirements\model.txt
```

For CUDA, install the CUDA-enabled PyTorch wheel matching your driver into the same environment. Verify the runtime imports:

```powershell
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -c "import qwen_asr, torch, transformers, soundfile, scipy; print('qwen-asr ok', torch.__version__, 'cuda', torch.cuda.is_available())"
```

If CUDA prints `False`, check the NVIDIA driver and the installed PyTorch wheel before continuing.

### 3. Install control-side helpers

```powershell
python -m pip install -r requirements\service.txt
```

This installs Flask for the HTTP Bridge and `requests`/`modelscope` for the downloader. Only Flask is required to run the WebUI and batch demos.

### 4. Download and verify the model

```powershell
python scripts\download_models.py
python scripts\download_models.py --check
```

Expected: `"ok": true`, 11 required files, total `4703055389` bytes. Model details are in `docs/MODELS.md`.

### 5. Fetch the LingoFuse native runtime

```powershell
powershell -ExecutionPolicy Bypass -File scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"
```

This copies `LingoFuse64.dll`, `z_ipc_64.dll`, `mimalloc64.dll`, and `mimalloc-redirect.dll` into `deploy\`. The service and Pascal demo need these files. They are ignored by Git.

### 6. Run the one-shot self-test

CPU:

```powershell
$env:ASR_DEVICE = 'cpu'
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

CUDA:

```powershell
$env:ASR_DEVICE = 'cuda'
$env:ASR_DTYPE = 'float32'
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

The output is a JSON object with `"ok": true`, `"data.text"`, `"data.language"`, `"data.device"`, `"data.compute_type"`, `"data.elapsed_s"`, and `"data.rtf"`. The first call loads the model; allow up to 300 seconds on a cold machine.

Or use the PowerShell helper:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_selftest.ps1 -LabRoot $env:ASR_LAB_ROOT -Audio samples\en.mp3 -Language en -Device cpu
```

### 7. Start the resident service

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -Stop
```

The service listens on LingoFuse `ipc:asr`, App `ASR`. It loads the model lazily on the first `asr.transcribe` call. Logs go to `logs\`.

## Configuration reference

`config/service.json` controls the service:

- `app`: `ASR`.
- `endpoint`: `ipc:asr`.
- `out_dir`: `${ASR_LAB_ROOT}/out`.
- `default_model`: `qwen3-asr-1.7b`.
- `max_audio_bytes`: 268,435,456 (256 MB).
- `worker_start_timeout_s`: 600.
- `worker_call_timeout_s`: 600.
- `models.qwen3-asr-1.7b.adapter`: `qwen3_asr`; selects `src/zasr/workers/qwen3_asr.py`.
- `models.qwen3-asr-1.7b.python`: `${ASR_LAB_ROOT}/envs/qwen3-asr/Scripts/python.exe`; the service falls back to the Unix path when needed.
- `models.qwen3-asr-1.7b.model_dir`: `${ASR_LAB_ROOT}/models/Qwen3-ASR-1.7B`.
- `models.qwen3-asr-1.7b.required_files`: the 11 runtime files checked before ready.
- `models.qwen3-asr-1.7b.device`: `auto`.
- `models.qwen3-asr-1.7b.dtype`: `auto` (CPU `float32`, CUDA `bfloat16`).
- `models.qwen3-asr-1.7b.max_new_tokens`: 512.
- `models.qwen3-asr-1.7b.max_inference_batch_size`: 1.
- `models.qwen3-asr-1.7b.languages`: `auto` plus 30 language codes.

The worker honors environment overrides: `ASR_DEVICE`, `ASR_DTYPE`, `ASR_MAX_NEW_TOKENS`, and `ASR_MAX_BATCH`.

## Build the Pascal CLI demo with FPC

```powershell
Pascal Make alternative: `pmmake demos\pascal\pmmake.pms --build --mode=Release` generates/corrects the `.lpi` project and builds via lazbuild (Z core units must be on the global FPC path; the executable name follows the `.lpr` base name).

powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<dir-containing-Z.Core.pas>" `
  -LingoFusePascalDir "<dir-containing-lingofuse_import.pas>"
```

The script compiles `demos\pascal\_1700_ZASR_Qwen3_ASR_CLI\zasr_demo_cli.lpr` in Delphi mode, adds `clients\pascal` (including the local `ASR.ShellRunner.pas`) to the unit path, and writes `demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe`. On Windows it copies the four DLLs from `deploy\` beside the executable.

The Pascal units are written in plain Object Pascal compatible with Delphi and FPC. This release executed the FPC 3.2.2 build on Windows x64; a separate Delphi IDE build was not executed.

## Run the Pascal CLI demo

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
$env:ASR_SERVICE_PYTHON = "python.exe"
# Optional for GPU:
$env:ASR_DEVICE = 'cuda'
$env:ASR_DTYPE = 'float32'
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --auto
```

`--auto` finds the service script, starts the service, runs ten checks (service ready, connect, info, models, languages, transcription, unknown model error, missing audio error, model ready, clean stop), and exits 0 on success. Result JSON is written beside the executable as `_1700_ZASR_Qwen3_ASR_CLI_result.json`.

Single custom transcription:

```powershell
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --transcribe --audio=samples\en.mp3 --language=en --keep-service
```

See `demos\pascal\_1700_ZASR_Qwen3_ASR_CLI\README.md` for all options.

## Run the WebUI and mobile web demo

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 `
  -LabRoot $env:ASR_LAB_ROOT -Python "python.exe" -BridgePort 8082 -WebPort 8092
```

The script starts three processes if needed: the ASR service on `ipc:asr`, the LingoFuse HTTP Bridge on `127.0.0.1:8082`, and the WebUI server on port 8092. Open `http://127.0.0.1:8092/` locally; open `http://<host-ip>:8092/` from a phone on the same LAN. Opening `/?demo=en` or `/?demo=zh` runs a built-in sample automatically.

Stop everything:

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 -Stop
```

## Run the audio-file batch demo

Start the HTTP Bridge first (the WebUI launcher starts it, or run it directly):

```powershell
python -X utf8 vendor\lingofuse\bridge.py --endpoint ipc:asr --app ASR --port 8082 --timeout 600000 --no-precheck
```

Then run:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py `
  --input samples --language auto --out-dir out_batch
```

The batch demo writes `batch_report.json` and `batch_report.md` to the output directory.

## Linux and macOS

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
python3 -m venv "$ASR_LAB_ROOT/envs/qwen3-asr"
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install -r requirements/model.txt
python3 -m pip install -r requirements/service.txt
python3 scripts/download_models.py
bash scripts/run_selftest.sh --audio samples/en.mp3 --language auto
bash scripts/start_service.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh --stop
```

Copy `liblingofuse.so` and its dependent libraries into `deploy/` before using the service or Bridge on Unix. Linux was not runtime-verified in this release.

## Logs and diagnostics

- `logs\service_stdout.log`, `logs\service_stderr.log`: control service output.
- `logs\worker_*.log`: worker Python process output, including model load and tracebacks.
- `logs\bridge_*.log`, `logs\web_*.log`: HTTP Bridge and WebUI server output.
- Pascal CLI writes `_1700_ZASR_Qwen3_ASR_CLI_result.json` and a run log beside the executable.
- WebUI `/api/health` reports whether the service, Bridge, and model configuration are available.

If the console uses a legacy code page on Windows, prefix Python commands with `-X utf8` to avoid garbled CJK transcripts.