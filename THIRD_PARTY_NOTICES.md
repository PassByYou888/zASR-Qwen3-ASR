# Third-Party Notices

zASR-Qwen3-ASR original code and documentation are released under the Apache License 2.0 (see `LICENSE`). The project uses or references the following third-party components. Third-party components remain under their own licenses.

## Vendored source

### LingoFuse Python binding, HTTP Bridge, and Pascal binding helpers

- Location: `vendor/lingofuse/`, `clients/pascal/lingofuse_import.pas`, `clients/pascal/lingofuse_helper.pas`, `clients/pascal/ASR.ShellRunner.pas` (derived from the LingoFuse shell runner)
- Copyright: LingoFuse authors
- License: MIT
- Upstream: https://github.com/PassByYou888/LingoFuse
- License copy: `LICENSES/lingofuse-MIT.txt`
- Notes: `ASR.ShellRunner.pas` is a local modified copy of `Z.ShellRunner.pas` with an FPC UTF-8 to UTF-16 command-line fix.

## Model and inference runtime

### Qwen3-ASR-1.7B model weights

- Upstream model: `Qwen/Qwen3-ASR-1.7B`, Alibaba Qwen team
- Upstream project: https://github.com/QwenLM/Qwen3-ASR
- Model page: https://huggingface.co/Qwen/Qwen3-ASR-1.7B
- Default download mirror: https://www.modelscope.cn/models/PassByYou888/Qwen3-ASR-1.7B
- License: Apache-2.0
- License copy: `LICENSES/Qwen3-ASR-1.7B-Apache-2.0.txt`
- Notes: Model weights are not redistributed in this repository. `scripts/download_models.py` downloads the runtime files from ModelScope or the upstream Hugging Face repository.

### Qwen3-ASR inference code and `qwen-asr` Python package

- Upstream project: https://github.com/QwenLM/Qwen3-ASR
- Copyright: Alibaba Qwen team
- License: Apache-2.0
- License copy: `LICENSES/qwen3-asr-Apache-2.0.txt`
- Notes: Installed separately in the worker virtual environment from PyPI; not vendored in this repository. Validated with `qwen-asr 0.0.6`.

## Runtime dependencies installed separately

The worker environment installs these packages from PyPI (or a PyTorch wheel index). They are not redistributed in this repository:

- `torch` (PyTorch), BSD-3-Clause, https://github.com/pytorch/pytorch
- `transformers`, Apache-2.0, https://github.com/huggingface/transformers
- `numpy`, BSD-3-Clause, https://github.com/numpy/numpy
- `soundfile`, BSD-3-Clause, https://github.com/bastibe/python-soundfile
- `scipy`, BSD-3-Clause, https://github.com/scipy/scipy
- Optional `torchaudio`, BSD-2-Clause, https://github.com/pytorch/audio
- Optional `modelscope`, Apache-2.0, https://github.com/modelscope/modelscope
- Optional `requests`, Apache-2.0, https://github.com/psf/requests
- `flask`, BSD-3-Clause, https://github.com/pallets/flask (HTTP Bridge only)

## LingoFuse native runtime

- Location: `deploy/` (not committed to Git; fetched with `scripts/fetch_runtime.ps1`)
- Files: `LingoFuse64.dll`, `z_ipc_64.dll`, `mimalloc64.dll`, `mimalloc-redirect.dll`
- License: MIT (LingoFuse)
- Notes: Native runtime required by the resident service and Pascal demo.

## Data and samples

- `samples/en.mp3` and `samples/zh.mp3`: short speech samples used by the built-in demos.
- Batch evidence in `source-data/demo/` records local test runs on the repository samples and a third short Japanese speech sample. Absolute paths and machine-specific details were removed before committing.

## Trademarks

All product names, model names, and project names are the property of their respective owners. They are used only for identification and attribution.