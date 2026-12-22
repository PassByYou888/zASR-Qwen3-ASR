# -*- coding: utf-8 -*-
"""Download Qwen3-ASR-1.7B weights for zASR-Qwen3-ASR.

Default source: ModelScope repository ``PassByYou888/Qwen3-ASR-1.7B``.
Fallback source: Hugging Face ``Qwen/Qwen3-ASR-1.7B``.

Examples:
    python scripts/download_models.py
    python scripts/download_models.py --check
    ASR_LAB_ROOT=/opt/asr-lab python scripts/download_models.py --target /opt/asr-lab/models/Qwen3-ASR-1.7B
    python scripts/download_models.py --source huggingface

The download is safe to re-run: complete files are skipped, partial downloads
resume through a ``.part`` file, and the final directory is verified against
the eleven runtime files the worker needs.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
REQUIRED_FILES = [
    "chat_template.json",
    "config.json",
    "configuration.json",
    "generation_config.json",
    "merges.txt",
    "model-00001-of-00002.safetensors",
    "model-00002-of-00002.safetensors",
    "model.safetensors.index.json",
    "preprocessor_config.json",
    "tokenizer_config.json",
    "vocab.json",
]
OPTIONAL_FILES = ["README.md"]
MIN_SIZES = {
    "merges.txt": 1_500_000,
    "model-00001-of-00002.safetensors": 4_000_000_000,
    "model-00002-of-00002.safetensors": 450_000_000,
    "model.safetensors.index.json": 60_000,
    "tokenizer_config.json": 10_000,
    "vocab.json": 2_500_000,
}
DEFAULT_MS_REPO = "PassByYou888/Qwen3-ASR-1.7B"
DEFAULT_HF_REPO = "Qwen/Qwen3-ASR-1.7B"
MODELSCOPE_BASE = "https://www.modelscope.cn/models/{repo}/resolve/{revision}/{path}"
HUGGINGFACE_BASE = "https://huggingface.co/{repo}/resolve/{revision}/{path}"


def default_target() -> str:
    lab = os.environ.get("ASR_LAB_ROOT")
    if lab:
        return os.path.join(os.path.abspath(lab), "models", "Qwen3-ASR-1.7B")
    return os.path.join(REPO_ROOT, "data", "models", "Qwen3-ASR-1.7B")


def verify_dir(target: str):
    """Return (ok, files_report, missing, undersized, total_bytes)."""
    report = []
    missing = []
    undersized = []
    total = 0
    for name in REQUIRED_FILES:
        path = os.path.join(target, name)
        size = os.path.getsize(path) if os.path.isfile(path) else 0
        ok = size > 0 and size >= MIN_SIZES.get(name, 1)
        if not os.path.isfile(path):
            missing.append(name)
        elif not ok:
            undersized.append(name)
        if size:
            total += size
        report.append({"file": name, "bytes": size, "ok": ok})
    ok_all = not missing and not undersized
    return ok_all, report, missing, undersized, total


def _download_https(url: str, dest: str, timeout: float = 90.0) -> None:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    headers = {"User-Agent": "zASR-Qwen3-ASR-downloader/1.0"}
    if have > 0:
        headers["Range"] = "bytes=%d-" % have
    req = urllib.request.Request(url, headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            mode = "ab" if (have > 0 and status == 206) else "wb"
            if mode == "wb":
                have = 0
            total = 0
            cl = resp.headers.get("Content-Length")
            if cl and cl.isdigit():
                total = int(cl) + have
            with open(part, mode) as fh:
                last = 0.0
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    fh.write(chunk)
                    have += len(chunk)
                    now = time.time()
                    if now - last >= 2.0:
                        last = now
                        if total:
                            sys.stdout.write(
                                "  %s: %.1f / %.1f MB (%.0f%%)\n"
                                % (
                                    os.path.basename(dest),
                                    have / 1048576.0,
                                    total / 1048576.0,
                                    100.0 * have / total,
                                )
                            )
                        else:
                            sys.stdout.write("  %s: %.1f MB\n" % (os.path.basename(dest), have / 1048576.0))
                        sys.stdout.flush()
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 404):
            raise RuntimeError("HTTP %s for %s" % (exc.code, url))
        raise
    if os.path.getsize(part) <= 0:
        raise RuntimeError("downloaded file is empty: %s" % url)
    os.replace(part, dest)
    speed = (os.path.getsize(dest) / 1048576.0) / max(time.time() - t0, 0.001)
    print("  saved %s (%.1f MB, %.1f MB/s)" % (dest, os.path.getsize(dest) / 1048576.0, speed))


def _download_modelscope_sdk(repo: str, revision: str, target: str, allow_patterns) -> None:
    from modelscope import snapshot_download  # noqa: WPS433

    os.makedirs(target, exist_ok=True)
    snapshot_download(repo, revision=revision, local_dir=target, allow_patterns=allow_patterns)


def _download_https_files(repo: str, revision: str, target: str, base_tpl: str, files) -> None:
    os.makedirs(target, exist_ok=True)
    for name in files:
        dest = os.path.join(target, name)
        need = MIN_SIZES.get(name, 1)
        if os.path.isfile(dest) and os.path.getsize(dest) >= need:
            print("  skip %s (%d bytes)" % (name, os.path.getsize(dest)))
            continue
        url = base_tpl.format(repo=repo, revision=urllib.parse.quote(revision), path=urllib.parse.quote(name))
        print("[download] %s" % name)
        _download_https(url, dest)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Download and verify Qwen3-ASR-1.7B weights for zASR-Qwen3-ASR")
    ap.add_argument("--source", choices=["modelscope", "huggingface"], default="modelscope")
    ap.add_argument("--repo", default=None, help="override repository id")
    ap.add_argument("--revision", default="master", help="branch or tag (Hugging Face usually uses main)")
    ap.add_argument("--target", default=None, help="local model directory (default: ASR_LAB_ROOT/models/Qwen3-ASR-1.7B)")
    ap.add_argument("--check", action="store_true", help="verify local files only; do not download")
    ap.add_argument("--force", action="store_true", help="remove an existing target directory first")
    args = ap.parse_args(argv)

    target = os.path.abspath(args.target or default_target())
    if args.check:
        ok, report, missing, undersized, total = verify_dir(target)
        print(
            json.dumps(
                {
                    "ok": ok,
                    "target": target,
                    "total_bytes": total,
                    "files": report,
                    "missing": missing,
                    "undersized": undersized,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0 if ok else 1

    if args.force and os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target, exist_ok=True)

    ok, _report, _missing, _undersized, _total = verify_dir(target)
    if ok and not args.force:
        print("[ok] model already complete at %s (nothing to download)" % target)
        return 0

    repo = args.repo or (DEFAULT_MS_REPO if args.source == "modelscope" else DEFAULT_HF_REPO)
    revision = args.revision
    if args.source == "huggingface" and args.revision == "master":
        revision = "main"
    files = REQUIRED_FILES + [f for f in OPTIONAL_FILES if not os.path.isfile(os.path.join(target, f))]
    print("[zASR-Qwen3-ASR] source=%s repo=%s revision=%s target=%s" % (args.source, repo, revision, target))

    sdk_done = False
    if args.source == "modelscope":
        try:
            import modelscope  # noqa: F401,WPS433

            _download_modelscope_sdk(repo, revision, target, files)
            sdk_done = True
        except Exception as exc:  # noqa: BLE001
            print("[warn] ModelScope SDK download failed (%s: %s); falling back to HTTPS" % (type(exc).__name__, exc))
    if not sdk_done:
        base = MODELSCOPE_BASE if args.source == "modelscope" else HUGGINGFACE_BASE
        _download_https_files(repo, revision, target, base, REQUIRED_FILES)
        for name in files:
            if name in REQUIRED_FILES:
                continue
            try:
                _download_https_files(repo, revision, target, base, [name])
            except Exception as exc:  # noqa: BLE001
                print("[warn] optional %s not downloaded: %s" % (name, exc))

    ok, report, missing, undersized, total = verify_dir(target)
    print(
        json.dumps(
            {
                "ok": ok,
                "target": target,
                "total_bytes": total,
                "files": report,
                "missing": missing,
                "undersized": undersized,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())