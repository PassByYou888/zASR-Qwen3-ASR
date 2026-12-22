# 1702 — zASR-Qwen3-ASR Audio-File Batch Demo

`transcribe_files.py` scans one audio file or a folder of audio files, sends each file to the LingoFuse HTTP Bridge (`POST /ASR/asr.transcribe`), and writes JSON and Markdown reports.

## Requirements

- A running ASR service (`ipc:asr`) with the model downloaded and worker environment ready.
- A running LingoFuse HTTP Bridge on `http://127.0.0.1:8082` (default).
- Python 3.10+ standard library only.

Start the service and bridge using the WebUI launcher (it starts both plus the web page) or manually:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1
python -X utf8 vendor\lingofuse\bridge.py --endpoint ipc:asr --app ASR --port 8082 --timeout 600000 --no-precheck
```

## Run

Single file:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py `
  --input samples\en.mp3 --language en --out-dir out\batch_one
```

Directory:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py `
  --input samples --language auto --out-dir out\batch_samples
```

Recursive directory with custom extensions and bridge URL:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py `
  --input <audio-folder> --recursive --extensions wav,mp3 `
  --bridge http://127.0.0.1:8082 --out-dir out\batch_folder
```

## Options

- `--input`: audio file or folder (required).
- `--recursive`: include sub-folders.
- `--extensions`: comma-separated extensions; default is the service whitelist (wav, mp3, flac, m4a, ogg, opus, aac, wma, webm).
- `--language`: `auto` or any of the 30 zASR/Qwen3-ASR language codes: `zh`, `en`, `yue`, `ar`, `de`, `fr`, `es`, `pt`, `id`, `it`, `ko`, `ru`, `th`, `vi`, `ja`, `tr`, `hi`, `ms`, `nl`, `sv`, `da`, `fi`, `pl`, `cs`, `tl`, `fa`, `el`, `ro`, `hu`, `mk` (default `auto`).
- `--no-itn`: set the `use_itn` compatibility flag to false; Qwen3-ASR output is unaffected.
- `--model`: model id or alias (default `qwen3-asr-1.7b`).
- `--bridge`: bridge base URL (default `http://127.0.0.1:8082`).
- `--out-dir`: report directory; default `<repo>/out/batch_<timestamp>`.
- `--timeout`: per-file HTTP timeout in seconds (default 330).

## Output files

- `batch_report.json`: summary fields (`demo`, `generated_at`, `input`, `model`, `language`, `use_itn`, `bridge`, `total`, `ok_count`, `fail_count`, `total_audio_s`, `total_elapsed_s`, `wall_s`) and an `items` array. Each item contains `index`, `file`, `path`, `ok`, transcript fields (`text`, `raw_text`, `language`, `language_probability`, `device`, `compute_type`, `model`), timing (`duration_s`, `elapsed_s`, `rtf`, `wall_ms`), `audio_bytes`, and error fields when a file fails.
- `batch_report.md`: readable summary plus one section per file.
- Console output: header, per-file status line, transcript line, and summary.

## Verified results

Input: three local MP3 clips — English, Chinese, and Japanese — named `01_en.mp3`, `02_zh.mp3`, and `03_ja.mp3` for the test run. The built-in English and Chinese samples are in `samples/`; the Japanese clip was a local evaluation input and is not redistributed.

CPU run:

```text
Summary: 3/3 succeeded | audio 20.03s | inference 15.16s | wall 15.65s
```

Per-file inference: 5.19 s (7.18 s audio, RTF 0.723, en), 3.76 s (5.62 s audio, RTF 0.669, zh), and 6.20 s (7.23 s audio, RTF 0.858, ja), all on CPU with compute type `float32`.

CUDA run:

```text
Summary: 3/3 succeeded | audio 20.03s | inference 8.30s | wall 8.93s
```

Per-file inference: 2.90 s (7.18 s audio, RTF 0.403, en), 1.95 s (5.62 s audio, RTF 0.347, zh), and 3.46 s (7.23 s audio, RTF 0.478, ja), on CUDA with compute type `float32`.

Evidence: `source-data/demo/batch_cpu_20261223.json`, `.md`, `.log`, `batch_gpu_20261223.json`, `.md`, `.log`, and screenshot `demos/screenshots/1702_file_batch.jpg`.

## Notes and troubleshooting

- Files are processed sequentially. The service keeps the worker resident after the first call, so subsequent files avoid model load time.
- If the bridge is unreachable, the script records each file as failed in the report and exits with a non-zero code; start the service and bridge first.
- For large libraries, run in batches and keep individual clips reasonably short; long clips take longer and produce one full-transcript result.
- Qwen3-ASR may output Chinese in Traditional or Simplified characters depending on the clip; this is expected model behavior.
- `language_probability` is `0.0` in reports because Qwen3-ASR does not return a calibrated probability.
- Report paths reflect the machine that ran the batch. Sanitize absolute paths before sharing reports publicly; the evidence in `source-data/demo/` has already been sanitized.
- On Windows PowerShell, prefix Python with `-X utf8` if your console encoding causes garbled CJK output.