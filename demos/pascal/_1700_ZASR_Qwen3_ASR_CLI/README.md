# 1700 — zASR-Qwen3-ASR Pascal CLI Demo

`zasr_demo_cli.lpr` is the reference Object Pascal client and command-line demo for the zASR-Qwen3-ASR service (App `ASR`, endpoint `ipc:asr`). It compiles with FPC 3.2.2 in Delphi mode and uses the shared Pascal units in `clients/pascal/`.

## What it demonstrates

- Launching or attaching to the Python ASR service through `ASR.Service.Manager.pas`.
- Connecting a Pascal LingoFuse client to `ipc:asr`.
- Calling `asr.info`, `asr.list_models`, `asr.list_languages`, and `asr.transcribe`.
- Handling service errors (`UNKNOWN_MODEL`, `AUDIO_NOT_FOUND`).
- Writing a JSON result file and a plain-text run log beside the executable.
- Clean shutdown of a privately launched service.

## Build

From the repository root:

```powershell
$env:Z_CORE_DIR = '<libs>\zCore\src'
$env:LINGOFUSE_PASCAL_DIR = '<libs>\LingoFuse\pascal'
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1
```

Or pass paths explicitly:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<dir-containing-Z.Core.pas>" `
  -LingoFusePascalDir "<dir-containing-lingofuse_import.pas>"
```

The script compiles `zasr_demo_cli.lpr` with `fpc -Mdelphi`, adds `clients\pascal` to the unit path (including `ASR.ShellRunner.pas`), and copies the four LingoFuse DLLs from `deploy/` to `demos\pascal\Binary\`.

`ASR.ShellRunner.pas` is required for the FPC Windows build: it fixes UTF-8 to UTF-16 command-line conversion in `CreateProcessW` (`ASRBuildWideChar` uses `UTF8Decode` on FPC and keeps `BuildWideChar` on Delphi).

## Run

```powershell
$env:ASR_LAB_ROOT = '<data-root>'
$env:ASR_SERVICE_PYTHON = '<control-python>\python.exe'
$env:ASR_DEVICE = 'cpu'       # or 'cuda'
$env:ASR_DTYPE = 'float32'    # recommended for older GPUs; CPU default is float32
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --auto
```

Options:

- `--auto`: run the full 10-check self-test and exit. This is also the default when no mode flag is given.
- `--transcribe`: transcribe one file using an existing or newly started service.
- `--audio=<path>`: input audio file; the default is `samples/en.mp3` in self-test mode.
- `--language=<code>`: `auto` or any of the 30 languages listed by `asr.list_languages` (`zh`, `en`, `yue`, `ar`, `de`, `fr`, `es`, `pt`, `id`, `it`, `ko`, `ru`, `th`, `vi`, `ja`, `tr`, `hi`, `ms`, `nl`, `sv`, `da`, `fi`, `pl`, `cs`, `tl`, `fa`, `el`, `ro`, `hu`, `mk`).
- `--model=<id>`: default `qwen3-asr-1.7b`.
- `--no-itn`: set `use_itn` to false for API compatibility; Qwen3-ASR output is unaffected.
- `--endpoint=<endpoint>`: default `ipc:asr`.
- `--keep-service`: do not stop the service after the run.

Single-file example:

```powershell
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --transcribe --audio=samples\en.mp3 --language=en --keep-service
```

Set `$env:ASR_DEVICE = 'cuda'` or `'cpu'` to select the worker device for the run. For CUDA, `$env:ASR_DTYPE = 'float32'` is recommended on GPUs without fast `bfloat16` support. If `ASR_SERVICE_PYTHON` is unset, the service manager searches the project virtual environment and working Python installations, tests `import lingofuse`, and picks the first working control Python.

## Outputs

- `demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI_result.json`: structured run summary with `passed`, `total`, `ok`, each check, and transcription metadata.
- `demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI_run.log`: human-readable PASS/FAIL log.
- Console output ends with `RESULT: 10/10 PASS` on success; exit code is 0.

## The 10 checks

- `service_ready`
- `client_connect`
- `info`
- `list_models`
- `list_languages`
- `transcribe_qwen3_asr`
- `error_unknown_model`
- `error_missing_audio`
- `model_ready`
- `service_stopped`

## Verified evidence

- CPU: `10/10 PASS`, exit code 0, on Windows x64 with FPC 3.2.2.
- CUDA: `10/10 PASS`, exit code 0; the 7.18-second English sample transcribed in 3.35 seconds (RTF 0.466, device `cuda`, compute type `float32`). See `source-data/demo/_1700_ZASR_Qwen3_ASR_CLI_result_gpu.json` and `_1700_ZASR_Qwen3_ASR_CLI_run_gpu.log`.
- Screenshot: `demos/screenshots/1700_pascal_cli.jpg`.

## Troubleshooting

- If the demo cannot find `asr_lf_service.py`, run the executable from the repository layout under `demos\pascal\Binary\`; the service manager searches upward from the executable directory.
- If the service fails to start, inspect `demos\pascal\Binary\asr_service_stdout.log` and `logs\asr_service.log`.
- If the worker reports missing files or a missing Python environment, run `python scripts\download_models.py --check` and verify `envs\qwen3-asr\Scripts\python.exe` exists under your `ASR_LAB_ROOT`.
- If FPC reports `CreateProcess failed: 2`, verify the build included `clients\pascal` and compiled `ASR.ShellRunner.pas` instead of an older `Z.ShellRunner.pas`.
- The demo writes raw local paths into its result JSON and log. Sanitize any copied evidence before committing it to a public repository.