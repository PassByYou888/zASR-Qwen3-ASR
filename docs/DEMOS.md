# Demos

zASR-Qwen3-ASR ships three demos. They all call the same resident LingoFuse service and the same single model, `qwen3-asr-1.7b`.

- **1700:** Pascal CLI self-test and single-file transcription.
- **1701:** responsive WebUI and mobile web demo through the LingoFuse HTTP Bridge.
- **1702:** audio-file batch transcription with JSON and Markdown reports.

## Shared prerequisites

1. Set the data root:

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
```

The data root must contain `envs\qwen3-asr` (worker environment), `models\Qwen3-ASR-1.7B` (11 runtime files), and `out`.

2. Verify the model:

```powershell
python scripts\download_models.py --check
```

3. Make sure the LingoFuse native runtime is in `deploy\`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"
```

4. Optional device selection:

```powershell
$env:ASR_DEVICE = 'cpu'     # or 'cuda'
$env:ASR_DTYPE = 'float32'  # recommended override for older GPUs; CPU default is float32
```

The model loads on the first request. A cold request takes roughly 25 to 35 seconds on the validation machines; subsequent requests reuse the resident worker.

## 1700 — Pascal CLI demo

Directory: `demos\pascal\_1700_ZASR_Qwen3_ASR_CLI\`.

Build with FPC:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<dir-containing-Z.Core.pas>" `
  -LingoFusePascalDir "<dir-containing-lingofuse_import.pas>"
```

Run the 10-check self-test:

```powershell
$env:ASR_SERVICE_PYTHON = "python.exe"
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --auto
```

Checks performed:

1. `service_ready`: starts `asr_lf_service.py` if needed and waits for `asr.health`.
2. `client_connect`: connects to `ipc:asr`.
3. `info`: checks service name and default model.
4. `list_models`: checks `qwen3-asr-1.7b`.
5. `list_languages`: checks 31 entries including `auto`.
6. `transcribe_qwen3_asr`: transcribes `samples\en.mp3` and checks non-empty text.
7. `error_unknown_model`: checks the `UNKNOWN_MODEL` error path.
8. `error_missing_audio`: checks the `AUDIO_NOT_FOUND` error path.
9. `model_ready`: explicitly loads the model and checks ready state.
10. `service_stopped`: shuts down the service cleanly.

Result: `RESULT: 10/10 PASS`, exit code 0. The JSON report is written to `demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI_result.json`.

Single file:

```powershell
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --transcribe --audio=samples\en.mp3 --language=en --keep-service
```

Common options:

- `--auto`: run the full self-test and stop the service.
- `--keep-service`: leave the service running after the command.
- `--transcribe`: transcribe one audio file.
- `--audio=<path>`: input audio path.
- `--language=<code>`: `auto` or one of the 30 language codes from `asr.list_languages`.
- `--no-itn`: set `use_itn` to false for API compatibility; Qwen3-ASR output is unchanged.
- `--help`: print usage.

Verified result in this release: CUDA run `RESULT: 10/10 PASS`, English sample transcribed in 3.35 seconds (RTF 0.466, device `cuda`). Evidence: `source-data/demo/_1700_ZASR_Qwen3_ASR_CLI_result_gpu.json` and `_1700_ZASR_Qwen3_ASR_CLI_run_gpu.log`. The CPU run also produced `10/10 PASS`.

## 1701 — WebUI and mobile web demo

Directory: `demos\web\_1701_ZASR_Qwen3_ASR_WebUI\`.

Start:

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 `
  -LabRoot $env:ASR_LAB_ROOT -Python "python.exe" -BridgePort 8082 -WebPort 8092
```

The launcher starts three processes:

1. `asr_lf_service.py` on `ipc:asr` (App `ASR`).
2. `vendor\lingofuse\bridge.py` on `http://127.0.0.1:8082` exposing `POST /ASR/asr.transcribe`.
3. `serve_web_demo.py` on port 8092, serving the static page, upload proxy, and sample proxy.

URLs:

- Local desktop: `http://127.0.0.1:8092/`
- Phone on the same Wi-Fi/LAN: `http://<host-ip>:8092/`
- Auto-run English sample: `http://127.0.0.1:8092/?demo=en`
- Auto-run Chinese sample: `http://127.0.0.1:8092/?demo=zh`

Features:

- Upload WAV, MP3, FLAC, M4A, OGG, or other accepted audio up to 128 MB.
- Use built-in English or Chinese samples with one click.
- Choose spoken language (30 languages plus Auto) and model (`qwen3-asr-1.7b`).
- View transcript text, detected language, compute device, compute type, audio length, processing time, RTF, and copy/download the transcript.
- Language confidence shows `n/a` because Qwen3-ASR does not return a calibrated probability.
- The layout switches to a narrow mobile layout on phones.

Health check:

```powershell
Invoke-WebRequest -Uri 'http://127.0.0.1:8092/api/health' | Select-Object -ExpandProperty Content
```

Sample request through the WebUI proxy:

```powershell
$body = '{"name":"en.mp3","language":"en","use_itn":true,"model":"qwen3-asr-1.7b"}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8092/api/sample' -Method Post `
  -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 240
```

Verified result in this release: desktop and mobile screenshots on CUDA show the English sample transcribed in 3.39 seconds (RTF 0.472) and the Chinese sample in 1.56 seconds (RTF 0.277); a separate warm API call for the English sample returned in 2.567 seconds (RTF 0.3575). Screenshots: `demos/screenshots/1701_webui_desktop.jpg` and `demos/screenshots/1701_webui_mobile.jpg`.

Stop:

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 -Stop
```

## 1702 — Audio-file batch demo

Directory: `demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\`.

The batch client needs the ASR service and the LingoFuse HTTP Bridge on port 8082. Start them with the WebUI launcher, or manually:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
python -X utf8 vendor\lingofuse\bridge.py --endpoint ipc:asr --app ASR --port 8082 --timeout 600000 --no-precheck
```

Run on one file:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py `
  --input samples\en.mp3 --language en --out-dir out_batch_one
```

Run on a folder:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py `
  --input samples --language auto --out-dir out_batch
```

Options:

- `--input`: audio file or folder (required).
- `--recursive`: include sub-folders.
- `--extensions`: comma-separated extensions; default uses the service whitelist.
- `--language`: `auto` or one of the 30 zASR language codes (default `auto`).
- `--no-itn`: set `use_itn` to false for compatibility.
- `--model`: model id or alias (default `qwen3-asr-1.7b`).
- `--bridge`: bridge base URL (default `http://127.0.0.1:8082`).
- `--out-dir`: report directory; default `<repo>/out/batch_<timestamp>`.
- `--timeout`: per-file HTTP timeout in seconds (default 330).

Output files:

- `batch_report.json`: summary fields and an `items` array with per-file status, transcript, language, device, compute type, timing, audio bytes, and error fields.
- `batch_report.md`: readable report with one section per file.
- Console output: per-file status lines and a summary line.

Verified results in this release:

- **CPU:** 3/3 files succeeded (English, Chinese, Japanese MP3); 20.03 seconds of audio took 15.16 seconds of inference (RTF 0.669 to 0.858, wall 15.65 seconds). Evidence: `source-data/demo/batch_cpu_20261223.json`, `.md`, `.log`.
- **CUDA:** 3/3 files succeeded; 20.03 seconds of audio took 8.31 seconds of inference (RTF 0.347 to 0.478, wall 8.93 seconds). Evidence: `source-data/demo/batch_gpu_20261223.json`, `.md`, `.log`.

Notes:

- Files are processed sequentially. The worker stays resident after the first file, so only the first request pays model load time.
- For Chinese audio, Qwen3-ASR may output Traditional or Simplified characters depending on the audio; that is expected model behavior.
- Sanitize absolute paths before sharing batch reports publicly. Evidence under `source-data/demo/` has already been sanitized.
- On Windows PowerShell, prefix Python with `-X utf8` if the console encoding causes garbled CJK output.

## Screenshots

Real-run screenshots embedded at the end of `README.md`:

- `demos/screenshots/1700_pascal_cli.jpg`: Pascal CLI 10/10 PASS (CUDA).
- `demos/screenshots/1701_webui_desktop.jpg`: WebUI desktop transcription (CUDA).
- `demos/screenshots/1701_webui_mobile.jpg`: WebUI mobile layout transcription (CUDA).
- `demos/screenshots/1702_file_batch.jpg`: 3/3 multilingual batch transcription (CUDA).

Metadata and SHA-256 hashes are in `source-data/demo/screenshots_manifest.json`.