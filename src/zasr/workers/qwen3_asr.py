# -*- coding: utf-8 -*-
"""Qwen3-ASR 1.7B adapter (Transformers backend, offline local weights).

The worker owns one loaded ``qwen_asr.Qwen3ASRModel`` instance and serves
``transcribe`` commands one at a time. Everything runs offline from the local
model directory: ``config.json``, ``model-*.safetensors``, tokenizer files and
``preprocessor_config.json`` are read from ``spec["model_dir"]``.

Audio is decoded locally with ``soundfile`` and resampled to 16 kHz mono with
``scipy.signal.resample_poly`` before being passed to Qwen3-ASR.

Upstream code: https://github.com/QwenLM/Qwen3-ASR
Model family:  Qwen3-ASR 1.7B multilingual speech recognition model.
"""

from __future__ import annotations

import math
import os
import time
import wave

_state = {}

# ISO-style short codes used by the zASR API, mapped to canonical Qwen3-ASR
# language names accepted by qwen_asr.inference.utils.normalize_language_name.
LANG_TO_QWEN = {
    "zh": "Chinese",
    "en": "English",
    "yue": "Cantonese",
    "ar": "Arabic",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "pt": "Portuguese",
    "id": "Indonesian",
    "it": "Italian",
    "ko": "Korean",
    "ru": "Russian",
    "th": "Thai",
    "vi": "Vietnamese",
    "ja": "Japanese",
    "tr": "Turkish",
    "hi": "Hindi",
    "ms": "Malay",
    "nl": "Dutch",
    "sv": "Swedish",
    "da": "Danish",
    "fi": "Finnish",
    "pl": "Polish",
    "cs": "Czech",
    "tl": "Filipino",
    "fa": "Persian",
    "el": "Greek",
    "ro": "Romanian",
    "hu": "Hungarian",
    "mk": "Macedonian",
}
QWEN_TO_LANG = {v.lower(): k for k, v in LANG_TO_QWEN.items()}
SUPPORTED_LANGS = ["auto"] + list(LANG_TO_QWEN.keys())


def _audio_meta(path: str):
    """Return (duration_s, sample_rate, channels) using local decoders."""
    try:
        import soundfile as sf  # noqa: WPS433

        info = sf.info(path)
        return float(info.duration), int(info.samplerate), int(info.channels or 1)
    except Exception:  # noqa: BLE001
        pass
    try:
        with wave.open(path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 1
            return frames / float(rate), int(rate), int(wf.getnchannels())
    except Exception:  # noqa: BLE001
        pass
    return 0.0, 0, 0


def _decode_audio(path: str):
    """Decode an audio file to a contiguous 16 kHz mono float32 numpy array."""
    import numpy as np  # noqa: WPS433

    last_error = None
    data = None
    sr = 0
    try:
        import soundfile as sf  # noqa: WPS433

        data, sr = sf.read(path, dtype="float32", always_2d=False)
    except Exception as exc:  # noqa: BLE001
        last_error = exc

    if data is None:
        try:
            import torchaudio  # noqa: WPS433

            waveform, sr = torchaudio.load(path)
            if waveform.ndim == 2:
                waveform = waveform.mean(dim=0)
            data = waveform.detach().cpu().numpy().astype(np.float32)
        except Exception as exc:  # noqa: BLE001
            last_error = exc

    if data is None:
        raise RuntimeError("cannot decode audio file %s: %s" % (path, last_error))

    data = np.asarray(data, dtype=np.float32)
    if data.ndim > 1:
        data = data.mean(axis=1)
    sr = int(sr or 0)
    if sr <= 0:
        raise RuntimeError("audio sample rate is unknown: %s" % path)

    target_sr = 16000
    if sr != target_sr:
        from scipy.signal import resample_poly  # noqa: WPS433

        g = math.gcd(target_sr, sr)
        data = resample_poly(data, target_sr // g, sr // g).astype(np.float32)
    return np.ascontiguousarray(data, dtype=np.float32), sr


def _resolve_device(requested: str):
    import torch  # noqa: WPS433

    requested = (requested or "auto").strip().lower()
    cuda_count = int(torch.cuda.device_count()) if torch.cuda.is_available() else 0
    if requested == "auto":
        return ("cuda", cuda_count) if cuda_count > 0 else ("cpu", cuda_count)
    if requested.startswith("cuda") and cuda_count <= 0:
        raise RuntimeError(
            "CUDA device requested but torch.cuda.device_count() is 0; "
            "check the PyTorch CUDA installation or use ASR_DEVICE=cpu"
        )
    return requested, cuda_count


def _resolve_dtype(device: str, spec):
    import torch  # noqa: WPS433

    name = (os.environ.get("ASR_DTYPE") or spec.get("dtype") or "auto").strip().lower()
    if name in ("", "auto"):
        name = "bfloat16" if device.startswith("cuda") else "float32"
    mapping = {
        "float32": torch.float32,
        "fp32": torch.float32,
        "float16": torch.float16,
        "fp16": torch.float16,
        "bfloat16": torch.bfloat16,
        "bf16": torch.bfloat16,
    }
    if name not in mapping:
        raise ValueError("unsupported ASR_DTYPE %r (use float32, float16 or bfloat16)" % name)
    return name, mapping[name]


def init(spec, cfg):
    model_dir = spec.get("model_dir") or ""
    if not model_dir or not os.path.isdir(model_dir):
        raise FileNotFoundError("Qwen3-ASR-1.7B model directory not found: %s" % model_dir)

    import torch  # noqa: WPS433
    import qwen_asr as _qwen  # noqa: WPS433
    from qwen_asr import Qwen3ASRModel  # noqa: WPS433

    requested = os.environ.get("ASR_DEVICE") or spec.get("device") or "auto"
    device, cuda_count = _resolve_device(requested)
    dtype_name, dtype = _resolve_dtype(device, spec)
    device_map = "cuda:0" if device.startswith("cuda") else "cpu"

    max_new_tokens = int(os.environ.get("ASR_MAX_NEW_TOKENS") or spec.get("max_new_tokens") or 512)
    max_batch = int(os.environ.get("ASR_MAX_BATCH") or spec.get("max_inference_batch_size") or 1)

    t0 = time.time()
    model = Qwen3ASRModel.from_pretrained(
        model_dir,
        dtype=dtype,
        device_map=device_map,
        low_cpu_mem_usage=True,
        max_inference_batch_size=max_batch,
        max_new_tokens=max_new_tokens,
    )
    load_s = round(time.time() - t0, 3)

    try:
        import sys as _sys

        runtime_python = _sys.version.split()[0]
    except Exception:  # noqa: BLE001
        runtime_python = "unknown"

    cuda_name = ""
    if device.startswith("cuda") and torch.cuda.is_available():
        try:
            cuda_name = torch.cuda.get_device_name(0)
        except Exception:  # noqa: BLE001
            cuda_name = ""

    languages = spec.get("languages") or SUPPORTED_LANGS
    if not isinstance(languages, list) or not languages:
        languages = list(SUPPORTED_LANGS)
    for required in ("auto", "zh", "en"):
        if required not in languages:
            languages.insert(0, required)

    _state.update(
        {
            "model": model,
            "model_dir": os.path.abspath(model_dir),
            "device": device,
            "compute_type": dtype_name,
            "model_id": "qwen3-asr-1.7b",
            "languages": list(languages),
            "max_new_tokens": max_new_tokens,
            "max_inference_batch_size": max_batch,
        }
    )
    return {
        "model_id": "qwen3-asr-1.7b",
        "backend": "qwen_asr.Qwen3ASRModel (Transformers)",
        "upstream_model": "Qwen/Qwen3-ASR-1.7B",
        "runtime": "qwen-asr %s / transformers %s / torch %s" % (
            getattr(_qwen, "__version__", "unknown"),
            getattr(__import__("transformers"), "__version__", "unknown"),
            getattr(torch, "__version__", "unknown"),
        ),
        "runtime_python": runtime_python,
        "device": device,
        "compute_type": dtype_name,
        "cuda_device": cuda_name,
        "cuda_device_count": cuda_count,
        "languages": list(languages),
        "features": ["multilingual-asr", "language-id", "chinese-dialects", "punctuated-output"],
        "load_s": load_s,
        "notes": "Offline local weights; 16 kHz mono audio recommended; CPU uses float32, CUDA uses bfloat16 by default.",
    }


def info():
    return {
        "model_id": _state.get("model_id", "qwen3-asr-1.7b"),
        "device": _state.get("device", "unknown"),
        "compute_type": _state.get("compute_type", "unknown"),
        "languages": list(_state.get("languages") or []),
    }


def _map_detected_language(raw: str) -> str:
    """Map Qwen canonical language names ('Chinese,English') to API codes."""
    raw = str(raw or "").strip()
    if not raw:
        return ""
    mapped = []
    for part in raw.split(","):
        key = part.strip().lower()
        if not key:
            continue
        mapped.append(QWEN_TO_LANG.get(key, key))
    return ",".join(mapped)


def transcribe(q):
    model = _state.get("model")
    if model is None:
        raise RuntimeError("Qwen3-ASR-1.7B model is not initialised")
    audio_path = os.path.abspath(str(q.get("audio_path") or ""))
    if not os.path.isfile(audio_path):
        raise FileNotFoundError("audio file not found: %s" % audio_path)

    language = str(q.get("language") or "auto").strip().lower()
    if language in ("", "detect", "auto-detect"):
        language = "auto"
    allowed = _state.get("languages") or []
    if allowed and language not in allowed:
        raise ValueError("language %r is not supported (choose from: %s)" % (language, ", ".join(allowed)))
    qwen_language = None if language == "auto" else LANG_TO_QWEN.get(language)
    if language != "auto" and not qwen_language:
        raise ValueError("language %r has no Qwen3-ASR mapping" % language)

    duration_s, src_sr, channels = _audio_meta(audio_path)
    t0 = time.perf_counter()
    audio_16k, decoded_sr = _decode_audio(audio_path)
    if duration_s <= 0.0:
        duration_s = len(audio_16k) / 16000.0
    results = model.transcribe(
        audio=(audio_16k, 16000),
        language=qwen_language,
        context=str(q.get("context") or "").strip()[:2000],
        return_time_stamps=False,
    )
    elapsed_s = time.perf_counter() - t0
    first = results[0] if results else None
    raw = str(getattr(first, "text", "") or "").strip()
    detected_raw = str(getattr(first, "language", "") or "")
    detected = _map_detected_language(detected_raw)
    if not detected:
        detected = language if language != "auto" else ""
    rtf = elapsed_s / duration_s if duration_s > 0 else 0.0
    segments = [{"start": 0.0, "end": round(duration_s, 3), "text": raw}] if raw else []
    return {
        "text": raw,
        "raw_text": raw,
        "language": detected,
        "requested_language": language,
        "language_probability": 0.0,
        "emotion": "",
        "event": "",
        "itn": True,
        "tags": [],
        "segments": segments,
        "duration_s": round(duration_s, 3),
        "sample_rate": int(src_sr or decoded_sr or 16000),
        "channels": int(channels or 1),
        "elapsed_s": round(elapsed_s, 3),
        "rtf": round(rtf, 4),
        "device": _state.get("device", "unknown"),
        "compute_type": _state.get("compute_type", "unknown"),
        "audio_path": audio_path,
        "audio_bytes": os.path.getsize(audio_path),
    }