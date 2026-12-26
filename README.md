# zASR-Qwen3-ASR

> **Z 系开源项目导航**：本项目属于 Z 系开源生态。项目入口 [zpascal.net](https://zpascal.net/) · 能力与下载总览 [zpascal.net](https://zpascal.net/) · 桌面工作台 [Z-Studio](https://zpascal.net/zstudio.html) · 开源主页 [GitHub @PassByYou888](https://github.com/PassByYou888) · 问题反馈 [Issues](https://github.com/PassByYou888/zASR-Qwen3-ASR/issues)

> 中文版：[README.md](README.md) | English version: [README_en.md](README_en.md)

**单后端独立语音识别（ASR）项目：通过 `qwen-asr` Python 包与 PyTorch/Transformers 运行 Qwen3-ASR 1.7B，封装为 LingoFuse 服务，带 Pascal 客户端与 CLI 演示、自适应 WebUI 与移动端网页演示、以及音频文件批量转写演示。**

zASR-Qwen3-ASR 是 zASR 系列中的 Qwen3-ASR 条目。每个 ASR 后端都作为独立仓库发布，并从本地权重离线加载单一模型后端。命名规则严格：`zTTS-<backend>` 只用于语音合成，`zASR-<backend>` 只用于语音识别。

本仓库只包含 `qwen3-asr-1.7b` 后端：`Qwen/Qwen3-ASR-1.7B`，通过 `qwen-asr` 与 PyTorch 在本地执行。不打包其他 ASR 引擎。模型权重不提交到 Git，而是从 ModelScope 镜像 `PassByYou888/Qwen3-ASR-1.7B` 单独下载，备用源为官方 Hugging Face 仓库 `Qwen/Qwen3-ASR-1.7B`。

## 亮点

- **单模型 Python 服务**：`asr_lf_service.py` 在端点 `ipc:asr` 上暴露 LingoFuse App `ASR`，只注册一个模型 `qwen3-asr-1.7b`。适配器位于 `src/zasr/workers/qwen3_asr.py`。
- **多语言识别**：30 种语言加自动语言检测（`asr.list_languages` 共 31 项），含中文、英文、粤语、日语、韩语、阿拉伯语、法语、德语、西班牙语、葡萄牙语、俄语等。Qwen3-ASR 1.7B 模型家族还记录了 22 种中文方言。
- **CPU 与 CUDA 支持**：CPU 上默认用 PyTorch `float32`，NVIDIA CUDA GPU 上默认 `bfloat16`。可用 `ASR_DEVICE=cpu|cuda` 与 `ASR_DTYPE=float32|float16|bfloat16` 覆盖。本版本中 CPU 与 CUDA 两条路径都实际运行并验证过；见 `docs/DEPENDENCIES.md`。
- **独立模型下载器**：`scripts/download_models.py` 校验 11 个必需运行时模型文件，优先从 ModelScope 下载，Hugging Face 为备用源。ModelScope 有官方 SDK 时用 SDK，否则回退标准库 HTTPS。
- **Pascal 客户端与 CLI 演示（1700）**：`clients/pascal/` 包含共享 ASR 客户端单元；`demos/pascal/_1700_ZASR_Qwen3_ASR_CLI/zasr_demo_cli.lpr` 是单后端 10 项检查自检，可用 FPC 3.2.2 构建并保持 Delphi 兼容写法。
- **自适应 WebUI 与移动端网页演示（1701）**：在桌面或手机浏览器上传音频片段或使用内置样例。请求经 LingoFuse HTTP Bridge（`POST /ASR/asr.transcribe`）转到常驻的 `ipc:asr` 服务。
- **音频文件批量演示（1702）**：转写单个文件或文件夹，写出 `batch_report.json` 与 `batch_report.md`。
- **原生上下文提示**：`asr.transcribe` 接受可选的 `context` 字符串（最多 2000 字符，别名 `prompt`），并传给 Qwen3-ASR 的 `context` 参数。响应回显 `requested_context` 与 `requested_context_chars`。
- **对新手友好的默认行为**：未设 `ASR_SERVICE_PYTHON` 时服务自动寻找可用的控制 Python；报告就绪前检查每个必需模型文件；对不支持的语言、缺失音频与未知模型给出清晰的错误码。

## 本版本已验证的结果

- **模型校验**：`scripts/download_models.py --check` 报告 `ok: true`，11 个必需文件齐全，总计 4,703,055,389 字节。
- **CPU 单次服务自检**：`ok: true`；7.18 秒英文样例用 4.80 秒转写完成（RTF 0.6685，设备 `cpu`，计算类型 `float32`）。证据：`source-data/demo/selftest_cpu_20261223.json`。
- **CUDA GPU 单次服务自检**：`ok: true`；同一样例用 3.507 秒转写完成（RTF 0.4884，设备 `cuda`，计算类型 `float32`）。证据：`source-data/demo/selftest_gpu_20261223.json`。
- **Windows x64 + CUDA GPU 上的 Pascal CLI**：`RESULT: 10/10 PASS`，退出码 0。英文样例用 3.35 秒转写完成（RTF 0.466，设备 `cuda`）。证据：`source-data/demo/_1700_ZASR_Qwen3_ASR_CLI_result_gpu.json` 与 `_1700_ZASR_Qwen3_ASR_CLI_run_gpu.log`。
- **Windows x64 CPU 上的 Pascal CLI**：CPU 验证那次运行中 `RESULT: 10/10 PASS`，退出码 0。
- **CUDA GPU 上经 HTTP Bridge 的 WebUI**：`/api/health` 返回 `ok: true`；内置英文样例在桌面截图那次运行中 3.39 秒完成（RTF 0.472），热态 API 调用 2.567 秒（RTF 0.3575）；中文样例在移动端截图那次运行中 1.56 秒完成（RTF 0.277）。截图见本 README 末尾。
- **CPU 上的文件批量演示**：3 个多语言 MP3 文件（英文、中文、日文）全部成功（3/3）；20.03 秒音频用 15.16 秒推理完成（RTF 0.669 到 0.858，实际耗时 15.65 秒）。证据：`source-data/demo/batch_cpu_20261223.json`、`.md` 与 `.log`。
- **CUDA GPU 上的文件批量演示**：3 个多语言 MP3 文件全部成功（3/3）；20.03 秒音频用 8.31 秒推理完成（RTF 0.347 到 0.478，实际耗时 8.93 秒）。证据：`source-data/demo/batch_gpu_20261223.json`、`.md` 与 `.log`。

## CPU 与 GPU

- **CPU**：安装 `requirements/model.txt` 中的包即可开箱运行。默认计算类型为 `float32`。在验证用 CPU 上，7.18 秒英文样例在模型加载后约需 4.8 秒（RTF 约 0.67）；新进程的首次调用还要付出约 25 到 35 秒的模型加载时间。CPU 内存需要容纳 4.70 GB 模型加 PyTorch 工作内存，建议至少 8 GB 可用内存。
- **GPU**：安装启用 CUDA 的 PyTorch 构建（本版本使用 `torch 2.10.0+cu126`），并确认 worker 环境中 `torch.cuda.is_available()` 为 `True`。`device` 保持 `auto`，或强制 `ASR_DEVICE=cuda`。在验证用 CUDA GPU 上，worker 以 `float32` 加载模型，测试样例的 RTF 达到 0.35 到 0.49。CUDA 默认 dtype 为 `bfloat16`；如果 GPU 没有快速的原生 `bfloat16`（例如较旧的计算能力），请设 `ASR_DTYPE=float32` 或 `ASR_DTYPE=float16`。CUDA 显存需容纳模型加推理激活，建议至少 8 GB 可用显存。
- **如何选择**：`device` 保持 `auto`。`torch.cuda.is_available()` 报告有 CUDA 设备时用 CUDA，否则用 CPU。在无 CUDA 的机器上强制 `ASR_DEVICE=cuda` 时，worker 会明确报错停止，而不是静默回退。
- **Qwen3-ASR 的重要输出差异**：Qwen3-ASR 返回带标点的完整转写文本，但不提供 Whisper 那样的语言概率或词/段时间戳。因此 zASR 响应保留通用结构，报告 `language_probability: 0.0`，并返回一个覆盖整段音频时长的区间。WebUI 对语言置信度显示 `n/a`。

## Python 依赖

本项目把轻量控制进程与重量级 worker 环境分开。控制进程与 worker 按设计使用不同的 Python 安装。

1. **控制服务与工具**：`asr_lf_service.py`、`src/zasr/`、WebUI 代理与文件批量客户端只用 Python 标准库加随仓的 `vendor/lingofuse` Python 绑定。建议 Python 3.10 或更新版本；本版本控制进程使用 Python 3.14.7。这些组件不需要第三方包。
2. **Worker 环境**：`src/zasr/workers/qwen3_asr.py` 运行在独立虚拟环境 `<data-root>/envs/qwen3-asr` 中。安装 `requirements/model.txt`：`qwen-asr>=0.0.1`、`torch>=2.2`、`transformers>=4.57`、`numpy>=1.24`、`soundfile>=0.12.1` 与 `scipy>=1.10.0`。本版本使用 Python 3.12.10、qwen-asr 0.0.6、torch 2.10.0+cu126、transformers 4.57.6、NumPy 2.5.5、soundfile 0.14.0 与 SciPy 1.18.1。CPU 推理用 CPU 版 PyTorch wheel 即可；GPU 推理需要 CUDA 版 PyTorch wheel。
3. **HTTP Bridge 与 WebUI 服务器**：WebUI 代理只用标准库。`vendor/lingofuse/bridge.py` 需要 Flask，可选的 ModelScope SDK 下载路径需要 `modelscope`。需要 WebUI 或 SDK 辅助下载时，把 `requirements/service.txt` 安装到控制 Python：`flask>=3.0`、`requests>=2.31.0` 与可选 `modelscope>=1.20.0`。

### 在 Windows 上安装 worker

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -m venv "$env:ASR_LAB_ROOT\envs\qwen3-asr"
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install -r requirements\model.txt
```

CUDA 场景请在 worker 环境中安装启用 CUDA 的 PyTorch 构建，而不是默认 PyPI wheel，例如按 https://pytorch.org/get-started/locally/ 的选择器，在安装 `requirements\model.txt` 之前或之后安装匹配的 `torch` 包。用下面的命令确认 CUDA：

```powershell
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu')"
```

### 在 Linux 或 macOS 上安装 worker

```bash
export ASR_LAB_ROOT="<path-to-data-root>"
python3 -m venv "$ASR_LAB_ROOT/envs/qwen3-asr"
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install --upgrade pip
"$ASR_LAB_ROOT/envs/qwen3-asr/bin/python" -m pip install -r requirements/model.txt
```

服务从 `config/service.json` 解析 worker 解释器（`${ASR_LAB_ROOT}/envs/qwen3-asr/Scripts/python.exe`），Windows 路径不存在时回退到 Linux 路径 `${ASR_LAB_ROOT}/envs/qwen3-asr/bin/python`。完整依赖说明与故障排查见 `docs/DEPENDENCIES.md`。

## 模型下载与校验

- **默认 ModelScope 仓库**：https://www.modelscope.cn/models/PassByYou888/Qwen3-ASR-1.7B
- **备用 Hugging Face 仓库**：https://huggingface.co/Qwen/Qwen3-ASR-1.7B
- **上游模型**：阿里巴巴 Qwen 团队的 Qwen3-ASR-1.7B，https://github.com/QwenLM/Qwen3-ASR 。模型许可：Apache-2.0。
- **运行时**：建立在 PyTorch 与 Transformers 之上的 `qwen-asr` Python 包。运行时许可：Apache-2.0。
- **必需的运行时文件**：`chat_template.json`、`config.json`、`configuration.json`、`generation_config.json`、`merges.txt`、`model-00001-of-00002.safetensors`、`model-00002-of-00002.safetensors`、`model.safetensors.index.json`、`preprocessor_config.json`、`tokenizer_config.json` 与 `vocab.json`。必需总大小：4,703,055,389 字节。
- **ModelScope 仓库中的可选文档文件**：`README.md`、`EVALUATION.md` 与 `SHA256SUMS.txt`，运行推理不需要。
- **下载位置**：`<data-root>/models/Qwen3-ASR-1.7B/`。权重绝不提交到 Git。

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py                 # 优先 ModelScope
python scripts\download_models.py --check         # 仅校验本地文件
python scripts\download_models.py --source huggingface
python scripts\download_models.py --target "<model-dir>" --check
```

预期校验输出：`ok: true`，11 个必需文件均为 `ok: true`，`total_bytes` 等于 4703055389。下载器跳过已完整的文件，通过 `.part` 文件续传，并对大型权重分片与分词器文件校验存在性与最小大小。见 `docs/MODELS.md`。

## 快速开始（Windows x64）

### 1. 准备数据根目录与模型

```powershell
cd <repository>
$env:ASR_LAB_ROOT = (Join-Path (Get-Location) 'data')
python scripts\download_models.py --check
```

若检查失败，去掉 `--check` 运行 `python scripts\download_models.py`。数据根目录下有 3 个子文件夹：`envs\qwen3-asr`（worker 解释器）、`models\Qwen3-ASR-1.7B`（权重）与 `out`（服务临时输出）。

### 2. 安装 worker 与 bridge 依赖

```powershell
python -m venv "$env:ASR_LAB_ROOT\envs\qwen3-asr"
& "$env:ASR_LAB_ROOT\envs\qwen3-asr\Scripts\python.exe" -m pip install -r requirements\model.txt
python -m pip install -r requirements\service.txt
```

### 3. 运行单次自检

```powershell
$env:ASR_DEVICE = 'cpu'
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

GPU 场景：

```powershell
$env:ASR_DEVICE = 'cuda'
$env:ASR_DTYPE = 'float32'   # 选对 GPU 最快的 dtype；float32 在较旧 GPU 上最安全
python -X utf8 asr_lf_service.py --selftest --audio samples\en.mp3 --language en
```

或使用辅助脚本：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_selftest.ps1 -LabRoot $env:ASR_LAB_ROOT -Audio samples\en.mp3 -Language en -Device cpu
```

成功运行会打印含 `"ok": true` 与转写文本的 JSON。首次调用需要加载模型（验证机器上约 25 到 35 秒），较慢的机器请预留最多 300 秒。

### 4. 启动常驻服务

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -Stop
```

若 LingoFuse 原生 DLL 不在 `deploy\` 中，请先运行 `scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"`。原生 DLL 与可执行文件不存入 Git。

### 5. 构建并运行 Pascal CLI 演示

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<path-to-Z.Core.pas-folder>" `
  -LingoFusePascalDir "<path-to-lingofuse-import-folder>"
.\demos\pascal\Binary\_1700_ZASR_Qwen3_ASR_CLI.exe --auto
```

> Pascal Make 替代方式：`pmmake demos\pascal\pmmake.pms --build --mode=Release` 会生成/校正 `.lpi` 工程并经 lazbuild 构建（Z 核心单元须位于全局 FPC 路径上；可执行文件名与 `.lpr` 基名一致）。

构建脚本会把 `deploy\` 中的 4 个 LingoFuse 运行时 DLL 复制到可执行文件旁。`--auto` 会启动服务、执行 10 项检查并停止服务。加 `--keep-service` 可保留常驻服务。用 `--transcribe --audio=<path> --language=<code>` 做单条自定义转写。全部选项请运行 `--help` 或看 `docs/DEMOS.md`。

### 6. 运行 WebUI 与移动端网页演示

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1
# 本机：http://127.0.0.1:8092/     同一局域网的手机：http://<host-ip>:8092/
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_Qwen3_ASR_WebUI\start_web_demo.ps1 -Stop
```

脚本会启动 3 个组件：`ipc:asr` 上的 `asr_lf_service.py`、`127.0.0.1:8082` 上的 LingoFuse HTTP Bridge、以及 8092 端口的 WebUI 代理。打开 `/?demo=en` 会自动运行内置英文样例；`/?demo=zh` 运行中文样例。

### 7. 运行音频文件批量演示

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_Qwen3_ASR_FileReader\transcribe_files.py --input samples --out-dir out_batch --language auto
```

批量演示需要 `127.0.0.1:8082` 上的 HTTP Bridge（由 WebUI 脚本启动）或自定义的 `--bridge` 地址。它接受单个音频文件或文件夹，写出 JSON 报告与 Markdown 报告。

## 快速开始（Linux / macOS）

Python 服务、worker、下载器、WebUI 代理与批量客户端均可移植。已包含 shell 辅助脚本：

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
python3 scripts/download_models.py
# 请先在 $ASR_LAB_ROOT/envs/qwen3-asr 创建 worker 环境。
# 请先把 liblingofuse.so 及其依赖库复制到 deploy/。
bash scripts/run_selftest.sh --audio samples/en.mp3 --language auto
bash scripts/start_service.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh
bash demos/web/_1701_ZASR_Qwen3_ASR_WebUI/start_web_demo.sh --stop
```

本版本未验证 Linux 与 macOS 的运行时行为。确切测试范围见 `PLATFORM_COMPATIBILITY.md`。

## 架构

```mermaid
flowchart LR
  P["Pascal CLI 1700"] -->|"LingoFuse ipc:asr (App ASR)"| S["asr_lf_service.py (Python 控制进程)"]
  W["WebUI 1701 (桌面 / 手机浏览器)"] --> H["serve_web_demo.py :8092"]
  F["文件批量 1702 (transcribe_files.py)"] -->|"POST /ASR/asr.transcribe"| B["LingoFuse HTTP Bridge :8082"]
  H -->|"POST /ASR/asr.transcribe"| B
  B --> S
  S --> C["worker qwen3_asr.py (envs/qwen3-asr + qwen-asr + PyTorch，CPU float32 / CUDA 默认 bfloat16)"]
  C --> D["models/Qwen3-ASR-1.7B (11 个运行时文件，4.70 GB)"]
  C --> O["UTF-8 JSON 转写结果、语言、单区间耗时、设备、RTF"]
```

## 仓库结构

- `asr_lf_service.py`：服务入口（`--info`、`--models`、`--selftest --audio`、常驻服务）。
- `src/zasr/`：服务配置、协议、worker 管理、LingoFuse 传输，以及唯一的 worker `workers/qwen3_asr.py`。
- `config/service.json`：`qwen3-asr-1.7b` 的服务配置；`device` 为 `auto`，`dtype` 为 `auto`，`max_new_tokens` 为 512，`max_inference_batch_size` 为 1，语言列表含 30 种语言加 `auto`。
- `download_models.py`、`scripts/download_models.py`：模型下载器与校验器。
- `requirements/model.txt`：worker 依赖。`requirements/service.txt`：HTTP Bridge 与可选下载辅助。
- `vendor/lingofuse/`：随仓的 LingoFuse Python 绑定与 HTTP Bridge（MIT）。
- `clients/pascal/`：Pascal 客户端单元（`ASR.Types.pas`、`ASR.Json.pas`、`ASR.Protocol.pas`、`ASR.Client.pas`、`ASR.Service.Manager.pas`、`ASR.ShellRunner.pas` 及 LingoFuse 绑定）。`ASR.ShellRunner.pas` 是 LingoFuse shell runner 的本地 FPC 兼容副本，带 UTF-8 到 UTF-16 命令行修正。
- `demos/pascal/_1700_ZASR_Qwen3_ASR_CLI/`：Pascal CLI 演示源码；构建产物输出到 `demos/pascal/Binary/` 并被 Git 忽略。
- `demos/web/_1701_ZASR_Qwen3_ASR_WebUI/`：自适应 WebUI 与移动端网页演示（`index.html`、`serve_web_demo.py`、Windows 与 Unix 启动脚本）。
- `demos/file_batch/_1702_ZASR_Qwen3_ASR_FileReader/`：音频文件批量转写演示（`transcribe_files.py`）。
- `demos/screenshots/`：真实运行的 JPG 截图，嵌在本 README 末尾。
- `samples/`：内置英文（`en.mp3`）与中文（`zh.mp3`）音频样例。
- `source-data/demo/`：脱敏的真实运行证据（CPU/GPU 检查、批量报告、模型校验）。
- `scripts/`：模型下载、运行时获取、服务启动、自检、Pascal 构建与 Unix shell 辅助脚本。
- `docs/`：依赖、模型、演示、构建/运行与 API 文档。
- `LICENSES/`、`THIRD_PARTY_NOTICES.md`、`LICENSE`：许可与第三方声明。

## 服务行为与限制

- **LingoFuse API**：`asr.info`、`asr.health`、`asr.list_models`、`asr.list_languages`、`asr.transcribe`、`asr.ping`、`asr.bye` 与 `asr.shutdown`。完整请求与响应字段见 `docs/API.md`。
- **上下文提示**：`asr.transcribe` 接受 `context`（或别名 `prompt`），去除首尾空白并截断到 2000 字符后转给 Qwen3-ASR。响应回显 `requested_context` 与 `requested_context_chars`。
- **接受的音频**：WAV、MP3、FLAC、OGG 以及 `libsndfile` 支持的其他格式由 `soundfile` 在本地解码；`scipy` 负责重采样到 16 kHz 单声道。AAC、M4A、WMA 与 WebM 能通过控制服务的扩展名检查，但未安装合适后端时不保证能解码。16 kHz 单声道 WAV 是最稳妥的输入。
- **音频大小**：服务接受最大 256 MB 的文件；WebUI 上传代理最大 128 MB。
- **长音频**：Qwen3-ASR 加载长片段并在内部按块解码；服务返回一条转写文本和一个覆盖文件时长的区间。交互式演示建议保持片段较短（几十秒），让浏览器只等待几秒。
- **语言**：传 `language: "auto"` 自动检测，或传 `asr.list_languages` 列出的 30 种语言代码之一。强制指定错误的语言会降低准确率。根据音频与模型行为，Qwen 可能输出繁体或简体中文，这是预期行为。
- **ITN 标志**：`use_itn` 为与其他 zASR 后端 API 兼容而接受。Qwen3-ASR 直接产生带标点的文本，因此该标志不改变解码，只在响应中回显。
- **情感与事件字段**：返回空字符串，因为 Qwen3-ASR 不产生情感或音频事件标签。`language_probability` 为 `0.0`，因为 Qwen3-ASR 不返回校准过的概率；WebUI 显示 `n/a`。
- **网络**：权重装好后转写完全离线。除非用户为了手机演示把 WebUI 开放到局域网，下载器与 WebUI 服务器只用本机回环地址。

## 文档

- `docs/DEPENDENCIES.md`：Python 版本、包列表、CPU 与 CUDA 配置以及故障排查。
- `docs/MODELS.md`：模型仓库、文件、大小、下载、校验与许可。
- `docs/DEMOS.md`：演示 1700、1701、1702 的启动与验证。
- `docs/BUILD_AND_RUN.md`：从零构建、启动服务与编译 Pascal 演示。
- `docs/API.md`：LingoFuse API、错误码与 HTTP Bridge / WebUI 路由。
- `PLATFORM_COMPATIBILITY.md`：已验证的平台与编译器范围。
- `demos/pascal/LEDGER.md`：演示编号与归属台账。

## 许可

- 本仓库原创代码与文档：Apache-2.0，见 `LICENSE`。
- 第三方源码、模型权重与依赖许可：见 `THIRD_PARTY_NOTICES.md` 与 `LICENSES/`。
- 模型权重：Apache-2.0；qwen-asr 运行时：Apache-2.0；PyTorch：BSD-3-Clause；Transformers：Apache-2.0；LingoFuse：MIT；Flask：BSD-3-Clause。

## 演示截图

### 1700 · Pascal CLI 自检（`10/10 PASS`, CUDA)

![Pascal CLI 10/10 全部通过](demos/screenshots/1700_pascal_cli.jpg)

### 1701 · WebUI 桌面端 （LingoFuse HTTP Bridge 转发至 ipc:asr，CUDA）

![WebUI 桌面端](demos/screenshots/1701_webui_desktop.jpg)

### 1701 · WebUI 窄屏 / 移动端布局

![WebUI 移动端](demos/screenshots/1701_webui_mobile.jpg)

### 1702 · 音频文件批量转写演示（3/3 个多语种文件，CUDA）

![文件批量演示](demos/screenshots/1702_file_batch.jpg)

<!-- ZMODELS:START -->
## 可用大模型（ModelScope PassByYou888）

本项目的本地大模型由 [PassByYou888](https://www.modelscope.cn/organization/PassByYou888) 托管在 ModelScope，共 15 个适用模型；每个模型在本项目中的作用、原始发源地（上游）、许可与下载命令见 [MODELS.md](MODELS.md)，网站存档见 [zpascal.net/models.html](https://zpascal.net/models.html)。

适用模型：`campplus-3dspeaker-16k`、`frcrn-ans-cirm-16k`、`emotion2vec-plus-large`、`zipformer-audio-tagging`、`dolphin-cn-dialect-base`、`dolphin-small`、`tele-speech-asr1.0-base`、`seaco-paraformer-large`、`belle-whisper-large-v3-turbo-zh-ct2`、`glm-asr-nano-2512`、`dolphin-cn-dialect-small`、`chinese-wav2vec2-base`、`speech-eres2netv2-sv-zh-cn-16k`、`speech-campplus-speaker-diarization-common`、`tele-speech-asr1.0-large-kespeech`
<!-- ZMODELS:END -->
