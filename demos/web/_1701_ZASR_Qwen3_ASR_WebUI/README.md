# 1701 — zASR-Qwen3-ASR Responsive WebUI Demo

A self-contained browser demo for desktop and mobile that sends audio to the local zASR-Qwen3-ASR service through the LingoFuse HTTP Bridge.

## Features

- Dark glassmorphism responsive layout for desktop and narrow phone screens.
- Drag-and-drop or click-to-select audio upload (WAV, MP3, FLAC, M4A, OGG, OPUS, AAC, WMA, WEBM; maximum upload size 128 MB).
- Built-in English and Chinese sample clips (`samples/en.mp3`, `samples/zh.mp3`).
- Language selector: Auto plus 30 Qwen3-ASR languages (Chinese, English, Cantonese, Japanese, Korean, French, German, Spanish, Portuguese, Russian, Arabic, Thai, Vietnamese, Turkish, Hindi, Malay, Dutch, Swedish, Danish, Finnish, Polish, Czech, Filipino, Persian, Greek, Romanian, Hungarian, Macedonian, Indonesian, Italian).
- Transcript metadata cards for language, device, compute type, language confidence, audio length, processing time, and real-time factor. Qwen3-ASR does not return a calibrated language confidence, so the card displays `n/a`.
- Copy transcript and download transcript as `.txt`.
- Health indicator that calls `/api/health` and reports whether the bridge and resident service are reachable.
- No external CDN or third-party front-end library.

## Architecture

```mermaid
flowchart LR
  B["Browser (desktop or phone)"] -->|"GET /, /api/health, POST /api/sample, POST /api/transcribe"| W["serve_web_demo.py :8092"]
  W -->|"POST /ASR/asr.transcribe and /ASR/asr.ping"| H["LingoFuse HTTP Bridge :8082 (Flask)"]
  H -->|"LingoFuse ipc:asr, App ASR"| S["asr_lf_service.py"]
  S --> M["qwen3-asr-1.7b worker (CPU or CUDA, qwen-asr + PyTorch)"]
```

Audio uploaded in the browser is stored under `<out_dir>/uploads/` with a timestamped sanitized name and passed as a local file path to the service. It is not forwarded to any external server.

## Files

- `index.html`: complete UI, styles, and client-side JavaScript.
- `serve_web_demo.py`: standard-library HTTP server and bridge proxy.
- `start_web_demo.ps1`: Windows launcher for service, bridge, and WebUI; supports `-Stop`, `-Python`, `-LabRoot`, `-Endpoint`, `-BridgePort`, and `-WebPort`.
- `start_web_demo.sh`: Linux/macOS launcher with `--stop`, `--python=`, `--lab-root=`, `--bridge-port=`, and `--web-port=`.

## Start on Windows

```powershell
$env:ASR_LAB_ROOT = '<data-root>'
$env:ASR_SERVICE_PYTHON = '<control-python>\python.exe'
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1
```

The script starts any process that is not already running:

1. `asr_lf_service.py` on `ipc:asr`.
2. `vendor\lingofuse\bridge.py --endpoint ipc:asr --app ASR --port 8082 --timeout 600000 --no-precheck`.
3. `serve_web_demo.py --port 8092 --bridge http://127.0.0.1:8082`.

It prints `Local: http://127.0.0.1:8092/` and one or more `Phone: http://<PC-LAN-IP>:8092/` URLs. Opening `/?demo=en` or `/?demo=zh` selects and transcribes a built-in sample automatically.

Stop all three processes launched from this repository:

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 -Stop
```

## Start on Linux/macOS

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh --stop
```

Linux/macOS runtime was not verified in this release; the Python server and bridge are portable, but `liblingofuse.so` must be present in `deploy/` or on the library path.

## Requirements

- The ASR model is downloaded and verified under `$ASR_LAB_ROOT/models/Qwen3-ASR-1.7B`.
- The worker virtual environment exists at `$ASR_LAB_ROOT/envs/qwen3-asr` and has `requirements/model.txt` installed.
- The control Python has Flask installed (`python -m pip install -r requirements\service.txt`) so the HTTP Bridge can start.
- The LingoFuse native runtime is present in `deploy/`.

## API endpoints used by the page

- `GET /`: serves `index.html`.
- `GET /api/health`: pings the bridge and returns `ok`, `bridge`, `bridge_http`, `bridge_response`, `out_dir`.
- `POST /api/sample`: JSON `{"name":"en.mp3","language":"en","use_itn":true,"model":"qwen3-asr-1.7b"}`.
- `POST /api/transcribe?language=auto&use_itn=1&model=qwen3-asr-1.7b`: raw audio bytes; optional `X-Filename` header. The UI sends uploads to this route.

See `docs/API.md` for request and response details and error codes.

## Verified results

- `/api/health` returned `ok: true` with bridge HTTP 200.
- Built-in `en.mp3` sample on CUDA (`float32`): transcript `"The tribal chief then called for the boy, and presented him with fifty pieces of gold."` in 3.39 seconds (RTF 0.472) in the browser screenshot run and 2.567 seconds (RTF 0.3575) in a warm API call; the Chinese sample transcribed as `"開放時間：早上九點至下午五點。"` in 1.56 seconds (RTF 0.277) in the mobile screenshot run.
- CPU verification: the English sample transcribed in 4.73 seconds (RTF 0.659) in the browser run after load, and 4.777 seconds (RTF 0.6653) in a warm API call.
- Desktop screenshot at 1440x840 with CUDA results: `demos/screenshots/1701_webui_desktop.jpg`.
- Mobile/narrow screenshot at 520x1410 with CUDA results: `demos/screenshots/1701_webui_mobile.jpg`.
- Screenshot hashes and metadata: `source-data/demo/screenshots_manifest.json`.

## Troubleshooting

- **Page says ASR service offline:** open `http://127.0.0.1:8092/api/health` and check `bridge_http` and `bridge_response`. Start the bridge on port 8082 and ensure Flask is installed in the Python running `bridge.py`.
- **Phone cannot open the LAN URL:** confirm the phone and PC are on the same network, allow port 8092 through the local firewall, and use the printed LAN address. The server binds to `0.0.0.0` by default.
- **Port conflict:** change `-WebPort` or `-BridgePort` in the PowerShell launcher, or pass `--port` and `--bridge` to `serve_web_demo.py` directly. Update the file-batch demo bridge URL if you change the bridge port.
- **`BRIDGE_UNREACHABLE`:** the proxy cannot reach the bridge; start the bridge or verify the `--bridge` URL.
- **Model loading takes time on first request:** the first transcription starts the worker and loads the 4.70 GB Qwen3-ASR-1.7B weights; allow about 25 to 35 seconds. Later requests reuse the resident worker until the service stops.
- **CUDA selected but slow or failing:** set `ASR_DTYPE=float32` (or `float16`) before starting the WebUI; older GPUs may not have fast `bfloat16` support.
- **Upload rejected:** the file must be under 128 MB and use an allowed audio extension; convert large or unusual files to 16 kHz mono WAV first.
- **Language confidence shows `n/a`:** expected for Qwen3-ASR, which does not return a calibrated probability.