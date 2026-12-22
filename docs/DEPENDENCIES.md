# Dependencies and runtime environments

zASR-Qwen3-ASR has two Python environments by design:

- **Control process** (`asr_lf_service.py`, `src/zasr/`): lightweight, standard library plus the vendored LingoFuse Python binding. It talks to LingoFuse and spawns the worker process.
- **Worker process** (`src/zasr/workers/qwen3_asr.py`): heavy, runs Qwen3-ASR 1.7B with `qwen-asr`, PyTorch, and Transformers. It is installed in a dedicated virtual environment.

The HTTP Bridge (`vendor/lingofuse/bridge.py`) and the WebUI proxy also run in the control Python. The Bridge needs Flask; the rest of the WebUI and batch demo use only the standard library.

## Tested versions

- **Control Python:** Python 3.14.7 (Python 3.10+ is supported by the code).
- **Control packages:** `flask 3.1.3` for the LingoFuse HTTP Bridge; optional `requests` and `modelscope` for the downloader.
- **Worker Python:** Python 3.12.10.
- **Worker packages:** `qwen-asr 0.0.6`, `torch 2.10.0+cu126`, `transformers 4.57.6`, `numpy 2.5.5`, `soundfile 0.14.0`, `scipy 1.18.1`.
- **Model:** Qwen3-ASR-1.7B, 11 required runtime files, 4,703,055,389 bytes.
- **Devices verified:** CPU with `float32`; NVIDIA CUDA GPU with `float32`. The CUDA path was executed end to end with the CUDA-enabled PyTorch build above.

## Control process requirements

Install these into the control Python:

```powershell
python -m pip install -r requirements\service.txt
```

`requirements/service.txt` contains:

- `flask>=3.0`: required by `vendor/lingofuse/bridge.py` for the HTTP Bridge used by the WebUI and batch demo.
- `requests>=2.31`: used by the optional ModelScope SDK path and some download helpers.
- `modelscope>=1.20`: optional; `scripts/download_models.py` falls back to standard-library HTTPS when the SDK is not installed.

The Pascal CLI demo does not need Flask. It uses the vendored LingoFuse native runtime and starts `asr_lf_service.py` directly. Place the LingoFuse DLLs in `deploy\` with `scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"`.

## Worker environment requirements

`requirements/model.txt` contains:

- `qwen-asr>=0.0.1`: Qwen3-ASR model wrapper and inference pipeline.
- `torch>=2.2`: tensor runtime. A CPU-only wheel is enough for CPU inference; a CUDA wheel is required for GPU inference.
- `transformers>=4.57`: model loading and tokenizer/processor support used by `qwen-asr`.
- `numpy>=1.24`: audio arrays and numeric work.
- `soundfile>=0.12.1`: WAV/MP3/FLAC/OGG decoding through libsndfile.
- `scipy>=1.10.0`: resampling to 16 kHz mono.

Optional packages:

- `torchaudio`: optional extra audio decoder fallback for formats `soundfile` cannot open.
- `modelscope`: only needed for the control-side downloader; the worker does not need it at inference time.

### Windows worker setup

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -m venv "$env:ASR_LAB_ROOT\envs\qwen3-asr"
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install -r requirements\model.txt
```

### Linux or macOS worker setup

```bash
export ASR_LAB_ROOT="<path-to-data-root>"
python3 -m venv "$ASR_LAB_ROOT/envs/qwen3-asr"
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install --upgrade pip
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install -r requirements/model.txt
```

The service checks the Windows interpreter path first:
`${ASR_LAB_ROOT}/envs/qwen3-asr/Scripts/python.exe`, then the Unix path
`${ASR_LAB_ROOT}/envs/qwen3-asr/bin/python`.

## CPU mode

CPU is the simplest path and needs no NVIDIA software.

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
$env:ASR_DEVICE = 'cpu'
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

Behavior:

- `device: auto` falls back to CPU when `torch.cuda.is_available()` is false.
- Default dtype on CPU is `float32`.
- The model is loaded lazily on the first transcription and kept resident in the worker process.
- The first call includes model load time (roughly 25 to 35 seconds in the validation environment). Later calls reuse the loaded model.
- Memory: the weights are 4.70 GB; allow at least 8 GB of free RAM for PyTorch working memory and audio buffers.

Measured CPU result in this release: the 7.18-second English sample took 4.80 seconds after load (RTF 0.6685) in the one-shot self-test. The 3-file CPU batch processed 20.03 seconds of audio in 15.16 seconds of inference (RTF 0.669 to 0.858).

## GPU (CUDA) mode

GPU inference uses the same worker code and requires a CUDA-enabled PyTorch wheel in the worker environment.

1. Install PyTorch with the CUDA version matching your NVIDIA driver. The validated environment used `torch 2.10.0+cu126`.
2. Confirm CUDA visibility in the worker Python:

```powershell
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none')"
```

3. Set the device and dtype:

```powershell
$env:ASR_DEVICE = 'cuda'
$env:ASR_DTYPE = 'float32'   # or float16 / bfloat16 depending on the GPU
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

Dtype guidance:

- `auto` selects `bfloat16` on CUDA and `float32` on CPU.
- `bfloat16` is a good default on recent NVIDIA GPUs with native BF16 support.
- `float16` works on many GPUs and halves memory versus `float32`.
- `float32` is the safest fallback on older GPUs or when BF16/FP16 is unsupported or slow. The validation GPU run used `float32`.
- If CUDA is requested with `ASR_DEVICE=cuda` but `torch.cuda.is_available()` is false, the worker raises a clear error instead of silently switching to CPU.

VRAM: the 4.70 GB model plus activations needs roughly 6 to 10 GB depending on dtype and audio length. Use a GPU with at least 8 GB free VRAM for comfortable runs; close other GPU applications if allocation fails.

Measured GPU results in this release (CUDA, `float32`): the 7.18-second English sample took 3.507 seconds after load (RTF 0.4884) in the one-shot self-test and 3.35 seconds (RTF 0.466) in the Pascal CLI self-test. The 3-file multilingual batch processed 20.03 seconds of audio in 8.31 seconds of inference (RTF 0.347 to 0.478).

## Environment variables

- `ASR_LAB_ROOT`: data root containing `envs/qwen3-asr`, `models/Qwen3-ASR-1.7B`, and `out`. Required unless passed with `--lab-root` / `-LabRoot`.
- `ASR_SERVICE_PYTHON`: interpreter used to run the control service and worker manager. If unset, the service probes a working Python automatically.
- `ASR_DEVICE`: `auto`, `cpu`, or `cuda`. Overrides `device` in `config/service.json`.
- `ASR_DTYPE`: `float32`, `float16`, or `bfloat16`. Overrides `dtype` in `config/service.json`.
- `ASR_MAX_NEW_TOKENS`: maximum generated tokens per transcription (default 512).
- `ASR_MAX_BATCH`: maximum inference batch size (default 1).
- `ASR_BRIDGE_TIMEOUT_MS`: HTTP Bridge request timeout used by the WebUI and batch demos.

## Configuration file

`config/service.json` defines one model:

- `default_model`: `qwen3-asr-1.7b`.
- `models.qwen3-asr-1.7b.adapter`: `qwen3_asr`, selecting `src/zasr/workers/qwen3_asr.py`.
- `models.qwen3-asr-1.7b.model_dir`: `${ASR_LAB_ROOT}/models/Qwen3-ASR-1.7B`.
- `models.qwen3-asr-1.7b.required_files`: the 11 runtime files checked before the model is reported ready.
- `models.qwen3-asr-1.7b.device`: `auto`.
- `models.qwen3-asr-1.7b.dtype`: `auto` (CPU `float32`, CUDA `bfloat16`).
- `models.qwen3-asr-1.7b.max_new_tokens`: `512`.
- `models.qwen3-asr-1.7b.max_inference_batch_size`: `1`.
- `worker_start_timeout_s`: `600`; `worker_call_timeout_s`: `600`. These generous timeouts cover cold model load on slow disks and CPUs.

## Troubleshooting

- `Model directory not found`: check `ASR_LAB_ROOT`, then run `python scripts\download_models.py --check`. The expected directory is `<data-root>/models/Qwen3-ASR-1.7B`.
- `CUDA device requested but torch.cuda.device_count() is 0`: the worker environment has a CPU-only torch wheel, the NVIDIA driver is unavailable, or the GPU is not visible in this session. Install a CUDA PyTorch wheel or set `ASR_DEVICE=cpu`.
- CUDA out-of-memory: lower `ASR_DTYPE` to `float16` or `float32` if currently using a larger dtype, reduce `ASR_MAX_NEW_TOKENS`, or transcribe shorter clips.
- `cannot decode audio file`: `soundfile`/libsndfile does not support the format. Convert to 16 kHz mono WAV with FFmpeg, or install `torchaudio` in the worker environment.
- First request times out: the model is 4.70 GB and loads slowly on cold disks; keep the default 600-second worker timeout and check `logs/worker_*.log`.
- Worker keeps restarting: run the one-shot self-test to see the underlying Python traceback, then verify `qwen-asr`, `torch`, and `transformers` import in the worker environment.
- WebUI says bridge unreachable: install `flask` in the control Python and start the WebUI launcher, which starts the Bridge on port 8082.
- Pascal CLI says `CreateProcess failed: 2`: ensure `clients\pascal\ASR.ShellRunner.pas` is on the compiler search path; the FPC build script includes `clients\pascal` automatically. The local unit fixes UTF-8 to UTF-16 command-line conversion on FPC.