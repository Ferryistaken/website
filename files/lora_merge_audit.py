#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "numpy",
# ]
# ///
"""Audit whether a BF16 LoRA merge silently drops the fine-tune.

Round-to-nearest-even into BF16 has a 7-bit mantissa. A typical LoRA update
is smaller than half an ULP of the base weight, so (W + dW).bfloat16() can
write W back unchanged. This tool measures that without downloading a full
checkpoint: it range-reads safetensors headers and only the sampled tensors.

When a merged GGUF is quantized, the raw score <W_shipped - W, dW> / ||dW||^2
mixes the LoRA update with the base quantization residual Q(W) - W. The
matched score subtracts that residual: <W_shipped - Q(W), dW> / ||dW||^2.

Examples:
  uv run lora_merge_audit.py --base Qwen/Qwen4-35B-A3B \\
      --adapter banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF
  uvx --from . lora-merge-audit --base ... --adapter ... --json
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import struct
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

__version__ = "0.1.1"

F16_MAX = 65504.0
DEFAULT_SAMPLE = 16
USER_AGENT = f"lora-merge-audit/{__version__}"
HF_TOKEN = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")

GGML_TYPES = {
    0: "F32",
    1: "F16",
    2: "Q4_0",
    3: "Q4_1",
    6: "Q5_0",
    7: "Q5_1",
    8: "Q8_0",
    9: "Q8_1",
    10: "Q2_K",
    11: "Q3_K",
    12: "Q4_K",
    13: "Q5_K",
    14: "Q6_K",
    15: "Q8_K",
    16: "IQ2_XXS",
    17: "IQ2_XS",
    18: "IQ3_XXS",
    19: "IQ1_S",
    20: "IQ4_NL",
    21: "IQ3_S",
    22: "IQ2_S",
    23: "IQ4_XS",
    24: "I8",
    25: "I16",
    26: "I32",
    27: "I64",
    28: "F64",
    29: "IQ1_M",
    30: "BF16",
}

# (block size in elements, bytes per block)
GGML_BLOCK = {
    "F32": (1, 4),
    "F16": (1, 2),
    "BF16": (1, 2),
    "Q8_0": (32, 34),
    "Q3_K": (256, 110),
    "Q4_K": (256, 144),
    "Q5_K": (256, 176),
    "Q6_K": (256, 210),
    "IQ4_XS": (256, 136),
    "IQ2_XXS": (256, 66),
    "IQ2_XS": (256, 74),
}

KVALUES_IQ4NL = np.array(
    [-127, -104, -83, -65, -49, -35, -22, -10, 1, 13, 25, 38, 53, 69, 89, 113],
    dtype=np.float32,
)
KMASK_IQ2XS = np.array([1, 2, 4, 8, 16, 32, 64, 128], dtype=np.uint8)

# HF / PEFT module suffix -> llama.cpp GGUF tensor stem
GGUF_STEM = {
    "self_attn.q_proj": "attn_q",
    "self_attn.k_proj": "attn_k",
    "self_attn.v_proj": "attn_v",
    "self_attn.o_proj": "attn_output",
    "self_attn.qkv_proj": "attn_qkv",
    "mlp.gate_proj": "ffn_gate",
    "mlp.up_proj": "ffn_up",
    "mlp.down_proj": "ffn_down",
    "mlp.shared_expert.gate_proj": "ffn_gate_shexp",
    "mlp.shared_expert.up_proj": "ffn_up_shexp",
    "mlp.shared_expert.down_proj": "ffn_down_shexp",
    "linear_attn.in_proj_qkv": "attn_qkv",
    "linear_attn.in_proj_z": "attn_gate",
    "linear_attn.out_proj": "ssm_out",
    "linear_attn.in_proj_a": "ssm_alpha",
    "linear_attn.in_proj_b": "ssm_beta",
}


# ---------------------------------------------------------------------------
# IEEE-754 rounding
# ---------------------------------------------------------------------------

def fp32_to_bf16_rne(x: np.ndarray) -> np.ndarray:
    """Round float32 to BF16 with round-to-nearest-even, returned as float32.

    Finite values match torch.Tensor.bfloat16() bit-for-bit. NaNs become the
    canonical BF16 NaN that PyTorch writes (0xFFFF as BF16 bits).
    """
    x = np.asarray(x, dtype=np.float32)
    u = np.ascontiguousarray(x).view(np.uint32)
    lsb = (u >> np.uint32(16)) & np.uint32(1)
    rounded = (u + np.uint32(0x7FFF) + lsb) & np.uint32(0xFFFF0000)
    rounded = np.where(np.isnan(x), np.uint32(0xFFFF0000), rounded)
    return rounded.view(np.float32)


def fp32_to_bf16_sr(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Stochastic rounding from float32 to BF16, returned as float32.

    The 16 discarded bits are treated as a fraction of one BF16 ULP. A uniform
    16-bit draw rounds away from the truncated value with that probability, so
    E[SR(x)] = x for every finite x (away from overflow).
    """
    x = np.asarray(x, dtype=np.float32)
    u = np.ascontiguousarray(x).view(np.uint32)
    trunc = u & np.uint32(0xFFFF0000)
    frac = u & np.uint32(0xFFFF)
    draw = rng.integers(0, 65536, size=u.shape, dtype=np.uint16).astype(np.uint32)
    up = (draw < frac) & np.isfinite(x)
    # Adding 0x10000 steps one BF16 ULP in the IEEE bit pattern, including
    # for negative values (sign-magnitude). Overflow becomes Inf.
    out = trunc + np.where(up, np.uint32(0x10000), np.uint32(0))
    out = np.where(np.isnan(x), np.uint32(0xFFFF0000), out)
    return out.view(np.float32)


def fp32_to_f16_rne(x: np.ndarray) -> np.ndarray:
    """Round float32 to IEEE float16 (RNE) and return float32."""
    with np.errstate(over="ignore"):
        return np.asarray(x, dtype=np.float32).astype(np.float16).astype(np.float32)


def bf16_ulp(w: np.ndarray) -> np.ndarray:
    """ULP of |w| in BF16. Matches the audit ground-truth helper."""
    w = np.asarray(w, dtype=np.float32)
    u = np.abs(w).view(np.uint32)
    exp_bits = (u >> np.uint32(23)) & np.uint32(0xFF)
    ulp_exp = np.maximum(exp_bits.astype(np.int32) - 7, 1).astype(np.uint32)
    ulp = (ulp_exp << np.uint32(23)).view(np.float32)
    return np.where(exp_bits == 0, np.float32(2.0**-133), ulp)


def decode_tensor(raw: bytes, dtype: str, shape: tuple[int, ...]) -> np.ndarray:
    """Decode a safetensors payload to float32."""
    n = int(np.prod(shape)) if shape else 1
    if dtype == "BF16":
        u16 = np.frombuffer(raw, dtype="<u2", count=n)
        out = (u16.astype(np.uint32) << 16).view(np.float32)
    elif dtype == "F16":
        out = np.frombuffer(raw, dtype="<f2", count=n).astype(np.float32)
    elif dtype == "F32":
        out = np.frombuffer(raw, dtype="<f4", count=n).copy()
    elif dtype == "F64":
        out = np.frombuffer(raw, dtype="<f8", count=n).astype(np.float32)
    else:
        raise ValueError(f"unsupported tensor dtype {dtype}")
    return out.reshape(shape)


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def _f64(x: np.ndarray) -> np.ndarray:
    return np.asarray(x, dtype=np.float64)


def survival_metrics(delta: np.ndarray, dW: np.ndarray) -> dict[str, float]:
    """Compare a realised update `delta` against the intended LoRA update `dW`."""
    d = _f64(delta).ravel()
    t = _f64(dW).ravel()
    dw2 = float(np.dot(t, t))
    d_norm = float(np.sqrt(np.dot(d, d)))
    t_norm = float(np.sqrt(dw2))
    l1_t = float(np.sum(np.abs(t)))
    dot = float(np.dot(d, t))
    return {
        "zero_frac": float(np.mean(delta == 0.0)),
        "proj": (dot / dw2) if dw2 > 0 else 0.0,
        "cos": (dot / (d_norm * t_norm)) if d_norm > 0 and t_norm > 0 else 0.0,
        "l1_ratio": (float(np.sum(np.abs(d))) / l1_t) if l1_t > 0 else 0.0,
        "l2_ratio": (d_norm / t_norm) if t_norm > 0 else 0.0,
    }


def merge_metrics(W: np.ndarray, dW: np.ndarray, rng: np.random.Generator) -> dict[str, Any]:
    """BF16 RNE, F16 RNE, and BF16 stochastic-rounding merge metrics."""
    merged = W + dW
    d_bf16 = fp32_to_bf16_rne(merged) - W
    d_f16 = fp32_to_f16_rne(merged) - W
    d_sr = fp32_to_bf16_sr(merged, rng) - W
    half_ulp = np.float32(0.5) * bf16_ulp(W)
    max_abs_w = float(np.max(np.abs(W)))
    max_abs_merged = float(np.max(np.abs(merged)))
    w_norm = float(np.sqrt(np.sum(_f64(W) ** 2)))
    dw_norm = float(np.sqrt(np.sum(_f64(dW) ** 2)))
    out: dict[str, Any] = {
        "med_abs_W": float(np.median(np.abs(W))),
        "max_abs_W": max_abs_w,
        "med_abs_dW": float(np.median(np.abs(dW))),
        "rel_dW_W": (dw_norm / w_norm) if w_norm > 0 else 0.0,
        "theory_zero_frac": float(np.mean(np.abs(dW) < half_ulp)),
        "f16_safe": bool(max_abs_merged <= F16_MAX and max_abs_w <= F16_MAX),
        "max_abs_merged": max_abs_merged,
    }
    for prefix, delta in (("bf16", d_bf16), ("f16", d_f16), ("sr", d_sr)):
        for k, v in survival_metrics(delta, dW).items():
            out[f"{k}_{prefix}"] = v
    return out


def summarize(values: list[float]) -> dict[str, float]:
    a = np.asarray(values, dtype=np.float64)
    return {
        "median": float(np.median(a)),
        "mean": float(np.mean(a)),
        "min": float(np.min(a)),
        "max": float(np.max(a)),
    }


# ---------------------------------------------------------------------------
# Byte sources: local files and HTTP Range
# ---------------------------------------------------------------------------

class ByteSource:
    def read(self, start: int, end: int) -> bytes:
        """Read bytes [start, end] inclusive."""
        raise NotImplementedError

    def size(self) -> int | None:
        return None


class LocalSource(ByteSource):
    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(self.path)

    def read(self, start: int, end: int) -> bytes:
        with self.path.open("rb") as f:
            f.seek(start)
            data = f.read(end - start + 1)
        if len(data) != end - start + 1:
            raise IOError(f"short read {self.path}: wanted {end - start + 1}, got {len(data)}")
        return data

    def size(self) -> int | None:
        return self.path.stat().st_size


class HttpSource(ByteSource):
    def __init__(self, url: str, timeout: float = 120.0, retries: int = 4):
        self.url = url
        self.timeout = timeout
        self.retries = retries
        self._size: int | None = None

    def _headers(self, start: int | None = None, end: int | None = None) -> dict[str, str]:
        h = {"User-Agent": USER_AGENT}
        if HF_TOKEN:
            h["Authorization"] = f"Bearer {HF_TOKEN}"
        if start is not None and end is not None:
            h["Range"] = f"bytes={start}-{end}"
        return h

    def read(self, start: int, end: int) -> bytes:
        want = end - start + 1
        last_err: Exception | None = None
        for attempt in range(self.retries):
            try:
                req = urllib.request.Request(self.url, headers=self._headers(start, end))
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    status = getattr(resp, "status", None) or resp.getcode()
                    if status == 206:
                        data = resp.read(want)
                    elif status == 200 and start == 0:
                        # Range ignored, but a prefix read is still correct.
                        data = resp.read(want)
                    elif status == 200:
                        raise IOError(
                            f"server ignored Range for {self.url} (needed bytes {start}-{end})"
                        )
                    else:
                        raise IOError(f"HTTP {status} for {self.url}")
                    cr = resp.headers.get("Content-Range")
                    if cr and "/" in cr:
                        total = cr.rsplit("/", 1)[-1]
                        if total.isdigit():
                            self._size = int(total)
                if len(data) != want:
                    raise IOError(
                        f"short range read {self.url} [{start}-{end}]: got {len(data)}"
                    )
                return data
            except (urllib.error.URLError, TimeoutError, IOError) as exc:
                last_err = exc
                time.sleep(min(2**attempt, 8))
        raise IOError(f"failed to read {self.url} [{start}-{end}]: {last_err}")

    def size(self) -> int | None:
        if self._size is not None:
            return self._size
        req = urllib.request.Request(self.url, headers=self._headers(0, 0), method="GET")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            cr = resp.headers.get("Content-Range")
            if cr and "/" in cr and cr.rsplit("/", 1)[-1].isdigit():
                self._size = int(cr.rsplit("/", 1)[-1])
            elif resp.headers.get("Content-Length") and (getattr(resp, "status", 200) == 200):
                self._size = int(resp.headers["Content-Length"])
        return self._size


def hf_resolve(repo: str, filename: str, revision: str = "main") -> str:
    return f"https://huggingface.co/{repo}/resolve/{revision}/{filename}"


def hf_api_model(repo: str) -> dict[str, Any]:
    url = f"https://huggingface.co/api/models/{repo}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if HF_TOKEN:
        req.add_header("Authorization", f"Bearer {HF_TOKEN}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def looks_like_hf_repo(spec: str) -> bool:
    if spec.startswith(("http://", "https://", "/", ".", "~")):
        return False
    if Path(spec).exists():
        return False
    return bool(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/.*)?", spec))


def open_spec(spec: str, revision: str = "main") -> tuple[ByteSource, str]:
    """Open a local path, URL, or HuggingFace repo[/file] as a ByteSource."""
    if spec.startswith(("http://", "https://")):
        return HttpSource(spec), spec
    path = Path(spec).expanduser()
    if path.is_file():
        return LocalSource(path), str(path)
    if looks_like_hf_repo(spec):
        parts = spec.split("/")
        repo = "/".join(parts[:2])
        filename = "/".join(parts[2:]) if len(parts) > 2 else ""
        if not filename:
            raise ValueError(f"HuggingFace spec {spec!r} needs a filename")
        url = hf_resolve(repo, filename, revision)
        return HttpSource(url), url
    raise FileNotFoundError(spec)


# ---------------------------------------------------------------------------
# Safetensors
# ---------------------------------------------------------------------------

def parse_safetensors_header(src: ByteSource) -> tuple[int, dict[str, Any], dict[str, str]]:
    raw_len = src.read(0, 7)
    header_len = struct.unpack("<Q", raw_len)[0]
    if header_len <= 0 or header_len > 100_000_000:
        raise ValueError(f"implausible safetensors header length {header_len}")
    header = json.loads(src.read(8, 8 + header_len - 1).decode("utf-8"))
    meta = header.pop("__metadata__", {}) or {}
    return 8 + header_len, header, {str(k): str(v) for k, v in meta.items()}


def read_st_tensor(
    src: ByteSource, data_offset: int, info: dict[str, Any]
) -> np.ndarray:
    start, end = info["data_offsets"]
    raw = src.read(data_offset + start, data_offset + end - 1)
    shape = tuple(int(x) for x in info["shape"])
    return decode_tensor(raw, info["dtype"], shape)


class TensorStore:
    """Named tensors from a local dir/file or a HuggingFace safetensors repo."""

    def __init__(self, spec: str, revision: str = "main"):
        self.spec = spec
        self.revision = revision
        self.weight_map: dict[str, str] = {}
        self._headers: dict[str, tuple[ByteSource, int, dict[str, Any]]] = {}
        self._meta: dict[str, str] = {}
        self._index_bytes: bytes | None = None
        self._open(spec, revision)

    def _open(self, spec: str, revision: str) -> None:
        path = Path(spec).expanduser()
        if path.is_file() and path.suffix == ".safetensors":
            src = LocalSource(path)
            off, hdr, meta = parse_safetensors_header(src)
            self._headers[path.name] = (src, off, hdr)
            self.weight_map = {k: path.name for k in hdr}
            self._meta = meta
            return
        if path.is_dir():
            index = path / "model.safetensors.index.json"
            if index.is_file():
                self._index_bytes = index.read_bytes()
                wm = json.loads(self._index_bytes)["weight_map"]
                self.weight_map = wm
                return
            singles = sorted(path.glob("*.safetensors"))
            if len(singles) == 1:
                src = LocalSource(singles[0])
                off, hdr, meta = parse_safetensors_header(src)
                self._headers[singles[0].name] = (src, off, hdr)
                self.weight_map = {k: singles[0].name for k in hdr}
                self._meta = meta
                return
            raise FileNotFoundError(f"no safetensors index or single file in {path}")
        if spec.startswith(("http://", "https://")) and spec.endswith(".safetensors"):
            src = HttpSource(spec)
            off, hdr, meta = parse_safetensors_header(src)
            self._headers[spec] = (src, off, hdr)
            self.weight_map = {k: spec for k in hdr}
            self._meta = meta
            return
        if looks_like_hf_repo(spec) or (
            spec.count("/") == 1 and not Path(spec).exists()
        ):
            repo = spec
            filename = None
            parts = spec.split("/")
            if len(parts) > 2:
                repo = "/".join(parts[:2])
                filename = "/".join(parts[2:])
            if filename:
                url = hf_resolve(repo, filename, revision)
                src = HttpSource(url)
                off, hdr, meta = parse_safetensors_header(src)
                self._headers[filename] = (src, off, hdr)
                self.weight_map = {k: filename for k in hdr}
                self._meta = meta
                return
            # Sharded or single-file repo.
            try:
                idx_src = HttpSource(hf_resolve(repo, "model.safetensors.index.json", revision))
                # Index files are small; read the whole object.
                size = idx_src.size()
                if size is None:
                    raw = idx_src.read(0, 8_000_000)
                else:
                    raw = idx_src.read(0, size - 1)
                self._index_bytes = raw
                self.weight_map = json.loads(raw.decode("utf-8"))["weight_map"]
                self._repo = repo
                return
            except Exception:
                url = hf_resolve(repo, "model.safetensors", revision)
                src = HttpSource(url)
                off, hdr, meta = parse_safetensors_header(src)
                self._headers["model.safetensors"] = (src, off, hdr)
                self.weight_map = {k: "model.safetensors" for k in hdr}
                self._meta = meta
                self._repo = repo
                return
        raise FileNotFoundError(f"cannot open tensor store {spec}")

    def metadata(self) -> dict[str, str]:
        return dict(self._meta)

    def names(self) -> list[str]:
        return list(self.weight_map)

    def _shard(self, shard: str) -> tuple[ByteSource, int, dict[str, Any]]:
        if shard in self._headers:
            return self._headers[shard]
        path = Path(self.spec).expanduser()
        if path.is_dir():
            src: ByteSource = LocalSource(path / shard)
        elif path.is_file():
            src = LocalSource(path)
        elif hasattr(self, "_repo"):
            src = HttpSource(hf_resolve(self._repo, shard, self.revision))
        elif looks_like_hf_repo(self.spec):
            repo = "/".join(self.spec.split("/")[:2])
            src = HttpSource(hf_resolve(repo, shard, self.revision))
        else:
            raise FileNotFoundError(shard)
        off, hdr, meta = parse_safetensors_header(src)
        if meta and not self._meta:
            self._meta = meta
        self._headers[shard] = (src, off, hdr)
        return src, off, hdr

    def prefetch_headers(self, names: list[str], workers: int = 8) -> None:
        shards = sorted({self.weight_map[n] for n in names if n in self.weight_map})
        missing = [s for s in shards if s not in self._headers]
        if not missing:
            return
        with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            list(ex.map(self._shard, missing))

    def get(self, name: str) -> np.ndarray:
        if name not in self.weight_map:
            raise KeyError(name)
        src, off, hdr = self._shard(self.weight_map[name])
        if name not in hdr:
            raise KeyError(name)
        return read_st_tensor(src, off, hdr[name])

    def info(self, name: str) -> dict[str, Any]:
        src, off, hdr = self._shard(self.weight_map[name])
        return hdr[name]


ADAPTER_CANDIDATES = (
    "adapter_model.safetensors",
    "adapter_bf16.safetensors",
    "adapter.safetensors",
)


def resolve_adapter_spec(spec: str, revision: str = "main") -> str:
    path = Path(spec).expanduser()
    if path.is_file():
        return str(path)
    if path.is_dir():
        for name in ADAPTER_CANDIDATES:
            if (path / name).is_file():
                return str(path / name)
        sts = list(path.glob("*.safetensors"))
        if len(sts) == 1:
            return str(sts[0])
        raise FileNotFoundError(f"no adapter safetensors in {path}")
    if spec.startswith(("http://", "https://")):
        return spec
    if looks_like_hf_repo(spec) or spec.count("/") == 1:
        parts = spec.split("/")
        if len(parts) > 2:
            return spec
        repo = spec
        info = hf_api_model(repo)
        files = [s["rfilename"] for s in info.get("siblings") or []]
        for name in ADAPTER_CANDIDATES:
            if name in files:
                return f"{repo}/{name}"
        sts = [f for f in files if f.endswith(".safetensors")]
        if len(sts) == 1:
            return f"{repo}/{sts[0]}"
        raise FileNotFoundError(
            f"could not find an adapter safetensors in {repo}; tried {ADAPTER_CANDIDATES}"
        )
    raise FileNotFoundError(spec)


def resolve_gguf_spec(spec: str, revision: str = "main") -> str:
    path = Path(spec).expanduser()
    if path.is_file():
        return str(path)
    if spec.startswith(("http://", "https://")):
        return spec
    parts = spec.split("/")
    if len(parts) > 2:
        return spec
    if spec.count("/") == 1 and not path.exists():
        info = hf_api_model(spec)
        files = [s["rfilename"] for s in info.get("siblings") or [] if s["rfilename"].endswith(".gguf")]
        if len(files) == 1:
            return f"{spec}/{files[0]}"
        raise FileNotFoundError(
            f"{spec} has {len(files)} GGUF files; pass repo/filename.gguf"
        )
    raise FileNotFoundError(spec)


# ---------------------------------------------------------------------------
# LoRA pairing and name resolution
# ---------------------------------------------------------------------------

LORA_A_SUFFIXES = (".lora_A.weight", ".lora_A", ".lora_down.weight", ".lora_down")
LORA_B_SUFFIXES = (".lora_B.weight", ".lora_B", ".lora_up.weight", ".lora_up")


def _strip_suffix(name: str, suffixes: tuple[str, ...]) -> str | None:
    for s in suffixes:
        if name.endswith(s):
            return name[: -len(s)]
    return None


def find_lora_pairs(names: list[str]) -> list[tuple[str, str, str]]:
    """Return (prefix, key_A, key_B) for each LoRA pair."""
    a_map: dict[str, str] = {}
    b_map: dict[str, str] = {}
    for n in names:
        pa = _strip_suffix(n, LORA_A_SUFFIXES)
        pb = _strip_suffix(n, LORA_B_SUFFIXES)
        if pa is not None:
            a_map[pa] = n
        elif pb is not None:
            b_map[pb] = n
    pairs = []
    for prefix, ka in sorted(a_map.items()):
        kb = b_map.get(prefix)
        if kb:
            pairs.append((prefix, ka, kb))
    return pairs


def strip_peft_prefix(name: str) -> str:
    for p in (
        "base_model.model.",
        "base_model.",
        "model.model.",
    ):
        if name.startswith(p):
            name = name[len(p) :]
    return name


def candidate_base_names(prefix: str) -> list[str]:
    p = strip_peft_prefix(prefix)
    names = [p + ".weight", p]
    # Qwen multimodal wrappers keep language weights under language_model.
    if p.startswith("model.layers."):
        names.append(p.replace("model.layers.", "model.language_model.layers.", 1) + ".weight")
    if p.startswith("model.language_model.layers."):
        names.append(p.replace("model.language_model.layers.", "model.layers.", 1) + ".weight")
    if not p.startswith("model."):
        names.append("model." + p + ".weight")
        names.append("model.language_model." + p + ".weight")
    # Unique, preserve order
    seen = set()
    out = []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def resolve_base_name(prefix: str, weight_map: dict[str, str]) -> str:
    for cand in candidate_base_names(prefix):
        if cand in weight_map:
            return cand
    # Last resort: suffix match on the module path.
    tail = strip_peft_prefix(prefix)
    hits = [k for k in weight_map if k.endswith(tail + ".weight") or k.endswith(tail)]
    if len(hits) == 1:
        return hits[0]
    raise KeyError(f"no base weight for LoRA target {prefix}")


def layer_and_suffix(prefix: str) -> tuple[int | None, str]:
    p = strip_peft_prefix(prefix)
    m = re.search(r"(?:layers|blk)\.(\d+)\.(.*)$", p)
    if m:
        return int(m.group(1)), m.group(2)
    return None, p


def lora_scale(meta: dict[str, str], adapter_dir: Path | None, rank: int) -> float:
    alpha = None
    r = rank
    if "alpha" in meta:
        alpha = float(meta["alpha"])
    if "lora_alpha" in meta:
        alpha = float(meta["lora_alpha"])
    if "rank" in meta:
        r = int(float(meta["rank"]))
    if "r" in meta:
        r = int(float(meta["r"]))
    if adapter_dir is not None:
        cfg = adapter_dir / "adapter_config.json"
        if cfg.is_file():
            data = json.loads(cfg.read_text())
            alpha = float(data.get("lora_alpha", alpha if alpha is not None else r))
            r = int(data.get("r", r))
            if data.get("use_rslora"):
                return float(alpha) / (r ** 0.5)
    if alpha is None:
        alpha = float(r)
    if r <= 0:
        raise ValueError("LoRA rank must be positive")
    return float(alpha) / float(r)


def reconstruct_delta(A: np.ndarray, B: np.ndarray, scale: float) -> np.ndarray:
    if A.ndim != 2 or B.ndim != 2:
        raise ValueError(f"LoRA factors must be matrices, got {A.shape} and {B.shape}")
    # Standard PEFT: A is [rank, in], B is [out, rank].
    if A.shape[0] == B.shape[1]:
        dW = B @ A
    elif A.shape[1] == B.shape[0]:
        dW = A @ B
    else:
        raise ValueError(f"incompatible LoRA shapes A{A.shape} B{B.shape}")
    return (dW * np.float32(scale)).astype(np.float32)


# ---------------------------------------------------------------------------
# Sampling
# ---------------------------------------------------------------------------

def stratified_sample(
    pairs: list[tuple[str, str, str]],
    n: int,
    seed: int,
    layers: list[int] | None = None,
) -> list[tuple[str, str, str]]:
    if layers is not None:
        wanted = set(layers)
        pairs = [p for p in pairs if layer_and_suffix(p[0])[0] in wanted]
    if n <= 0 or n >= len(pairs):
        return list(pairs)
    rng = random.Random(seed)
    by_suf: dict[str, list[tuple[str, str, str]]] = {}
    for p in pairs:
        _, suf = layer_and_suffix(p[0])
        by_suf.setdefault(suf, []).append(p)
    for suf in by_suf:
        by_suf[suf].sort(key=lambda x: (layer_and_suffix(x[0])[0] is None, layer_and_suffix(x[0])[0] or 0, x[0]))
        rng.shuffle(by_suf[suf])
    suffixes = sorted(by_suf)
    rng.shuffle(suffixes)
    picked: list[tuple[str, str, str]] = []
    idx = {s: 0 for s in suffixes}
    while len(picked) < n:
        progressed = False
        for suf in suffixes:
            i = idx[suf]
            if i < len(by_suf[suf]):
                picked.append(by_suf[suf][i])
                idx[suf] = i + 1
                progressed = True
                if len(picked) >= n:
                    break
        if not progressed:
            break
    picked.sort(key=lambda x: x[0])
    return picked


# ---------------------------------------------------------------------------
# GGUF
# ---------------------------------------------------------------------------

class _Buf:
    def __init__(self, data: bytes):
        self.d = data
        self.p = 0

    def need(self, n: int) -> None:
        if self.p + n > len(self.d):
            raise EOFError("GGUF header truncated")

    def u8(self) -> int:
        self.need(1)
        v = self.d[self.p]
        self.p += 1
        return v

    def u32(self) -> int:
        self.need(4)
        v = struct.unpack_from("<I", self.d, self.p)[0]
        self.p += 4
        return v

    def u64(self) -> int:
        self.need(8)
        v = struct.unpack_from("<Q", self.d, self.p)[0]
        self.p += 8
        return v

    def string(self) -> str:
        n = self.u64()
        self.need(n)
        v = self.d[self.p : self.p + n].decode("utf-8", errors="replace")
        self.p += n
        return v

    def value(self, t: int) -> Any:
        if t == 0:
            return self.u8()
        if t == 1:
            self.need(1)
            v = struct.unpack_from("<b", self.d, self.p)[0]
            self.p += 1
            return v
        if t == 2:
            self.need(2)
            v = struct.unpack_from("<H", self.d, self.p)[0]
            self.p += 2
            return v
        if t == 3:
            self.need(2)
            v = struct.unpack_from("<h", self.d, self.p)[0]
            self.p += 2
            return v
        if t == 4:
            return self.u32()
        if t == 5:
            self.need(4)
            v = struct.unpack_from("<i", self.d, self.p)[0]
            self.p += 4
            return v
        if t == 6:
            self.need(4)
            v = struct.unpack_from("<f", self.d, self.p)[0]
            self.p += 4
            return v
        if t == 7:
            return self.u8() != 0
        if t == 8:
            return self.string()
        if t == 9:
            et = self.u32()
            n = self.u64()
            return [self.value(et) for _ in range(n)]
        if t == 10:
            return self.u64()
        if t == 11:
            self.need(8)
            v = struct.unpack_from("<q", self.d, self.p)[0]
            self.p += 8
            return v
        if t == 12:
            self.need(8)
            v = struct.unpack_from("<d", self.d, self.p)[0]
            self.p += 8
            return v
        raise ValueError(f"unknown GGUF value type {t}")


def read_growing(src: ByteSource, nbytes: int) -> bytes:
    size = src.size()
    end = nbytes - 1
    if size is not None:
        end = min(end, size - 1)
    return src.read(0, end)


def parse_gguf(src: ByteSource) -> dict[str, Any]:
    # Tokenizer arrays can be ~10 MB; grow until the header parses.
    buf = b""
    last_err: Exception | None = None
    for cap in (1 << 20, 4 << 20, 16 << 20, 32 << 20, 64 << 20):
        try:
            buf = read_growing(src, cap)
            return _parse_gguf_bytes(buf)
        except EOFError as exc:
            last_err = exc
            if src.size() is not None and cap >= src.size():
                break
    raise ValueError(f"could not parse GGUF header: {last_err}")


def _parse_gguf_bytes(data: bytes) -> dict[str, Any]:
    if data[:4] != b"GGUF":
        raise ValueError("not a GGUF file")
    b = _Buf(data)
    b.p = 4
    version = b.u32()
    n_tensors = b.u64()
    n_kv = b.u64()
    kv: dict[str, Any] = {}
    for _ in range(n_kv):
        key = b.string()
        vt = b.u32()
        kv[key] = b.value(vt)
    tensors: dict[str, Any] = {}
    for _ in range(n_tensors):
        name = b.string()
        ndims = b.u32()
        dims = [b.u64() for _ in range(ndims)]
        type_id = b.u32()
        offset = b.u64()
        tensors[name] = {
            "dims": dims,
            "type_id": type_id,
            "type": GGML_TYPES.get(type_id, str(type_id)),
            "offset": offset,
        }
    align = int(kv.get("general.alignment", 32))
    data_offset = ((b.p + align - 1) // align) * align
    return {
        "version": version,
        "kv": kv,
        "tensors": tensors,
        "data_offset": data_offset,
        "align": align,
    }


def ggml_nbytes(type_name: str, n_elem: int) -> int:
    if type_name not in GGML_BLOCK:
        raise ValueError(f"unsupported GGUF type {type_name}")
    bs, bb = GGML_BLOCK[type_name]
    if n_elem % bs != 0:
        raise ValueError(f"{type_name} element count {n_elem} is not a multiple of {bs}")
    return (n_elem // bs) * bb


def dequant_f32(raw: bytes, n: int) -> np.ndarray:
    return np.frombuffer(raw, dtype="<f4", count=n).copy()


def dequant_f16(raw: bytes, n: int) -> np.ndarray:
    return np.frombuffer(raw, dtype="<f2", count=n).astype(np.float32)


def dequant_bf16(raw: bytes, n: int) -> np.ndarray:
    u16 = np.frombuffer(raw, dtype="<u2", count=n)
    return (u16.astype(np.uint32) << 16).view(np.float32)


def dequant_q8_0(raw: bytes, n: int) -> np.ndarray:
    nb = n // 32
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 34)
    d = arr[:, 0:2].copy().view(np.float16).astype(np.float32)
    qs = arr[:, 2:34].view(np.int8).astype(np.float32)
    return (d * qs).reshape(n)


def dequant_q6_k(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 210)
    ql = arr[:, :128]
    qh = arr[:, 128:192]
    sc = arr[:, 192:208].view(np.int8).astype(np.float32)
    d = arr[:, 208:210].copy().view(np.float16).astype(np.float32)
    out = np.empty((nb, 256), dtype=np.float32)
    for half in range(2):
        ql_h = ql[:, half * 64 : (half + 1) * 64]
        qh_h = qh[:, half * 32 : (half + 1) * 32]
        sc_h = sc[:, half * 8 : (half + 1) * 8]
        q1 = ((ql_h[:, 0:32] & 0x0F) | (((qh_h >> 0) & 3) << 4)).astype(np.int32) - 32
        q2 = ((ql_h[:, 32:64] & 0x0F) | (((qh_h >> 2) & 3) << 4)).astype(np.int32) - 32
        q3 = ((ql_h[:, 0:32] >> 4) | (((qh_h >> 4) & 3) << 4)).astype(np.int32) - 32
        q4 = ((ql_h[:, 32:64] >> 4) | (((qh_h >> 6) & 3) << 4)).astype(np.int32) - 32
        base = half * 128
        for q, off, s0, s1 in ((q1, 0, 0, 1), (q2, 32, 2, 3), (q3, 64, 4, 5), (q4, 96, 6, 7)):
            out[:, base + off : base + off + 16] = d * sc_h[:, s0 : s0 + 1] * q[:, :16]
            out[:, base + off + 16 : base + off + 32] = d * sc_h[:, s1 : s1 + 1] * q[:, 16:]
    return out.reshape(n)


def unpack_k_scales_mins(sc_bytes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    nb = sc_bytes.shape[0]
    scales = np.empty((nb, 8), dtype=np.float32)
    mins = np.empty((nb, 8), dtype=np.float32)
    for j in range(4):
        scales[:, j] = sc_bytes[:, j] & 63
        mins[:, j] = sc_bytes[:, j + 4] & 63
    for j in range(4, 8):
        scales[:, j] = (sc_bytes[:, j + 4] & 0x0F) | ((sc_bytes[:, j - 4] >> 6) << 4)
        mins[:, j] = (sc_bytes[:, j + 4] >> 4) | ((sc_bytes[:, j] >> 6) << 4)
    return scales, mins


def dequant_q4_k(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 144)
    d = arr[:, 0:2].copy().view(np.float16).astype(np.float32)
    dmin = arr[:, 2:4].copy().view(np.float16).astype(np.float32)
    scales, mins = unpack_k_scales_mins(arr[:, 4:16])
    qs = arr[:, 16:144]
    out = np.empty((nb, 256), dtype=np.float32)
    for j in range(4):
        q = qs[:, j * 32 : (j + 1) * 32]
        sc1 = d * scales[:, 2 * j : 2 * j + 1]
        m1 = dmin * mins[:, 2 * j : 2 * j + 1]
        sc2 = d * scales[:, 2 * j + 1 : 2 * j + 2]
        m2 = dmin * mins[:, 2 * j + 1 : 2 * j + 2]
        out[:, j * 64 : j * 64 + 32] = sc1 * (q & 0x0F) - m1
        out[:, j * 64 + 32 : j * 64 + 64] = sc2 * (q >> 4) - m2
    return out.reshape(n)


def dequant_q5_k(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 176)
    d = arr[:, 0:2].copy().view(np.float16).astype(np.float32)
    dmin = arr[:, 2:4].copy().view(np.float16).astype(np.float32)
    scales, mins = unpack_k_scales_mins(arr[:, 4:16])
    qh = arr[:, 16:48]
    qs = arr[:, 48:176]
    out = np.empty((nb, 256), dtype=np.float32)
    u1, u2 = 1, 2
    for j in range(4):
        q = qs[:, j * 32 : (j + 1) * 32]
        sc1 = d * scales[:, 2 * j : 2 * j + 1]
        m1 = dmin * mins[:, 2 * j : 2 * j + 1]
        sc2 = d * scales[:, 2 * j + 1 : 2 * j + 2]
        m2 = dmin * mins[:, 2 * j + 1 : 2 * j + 2]
        hi1 = np.where((qh & u1) != 0, 16, 0)
        hi2 = np.where((qh & u2) != 0, 16, 0)
        out[:, j * 64 : j * 64 + 32] = sc1 * ((q & 0x0F) + hi1) - m1
        out[:, j * 64 + 32 : j * 64 + 64] = sc2 * ((q >> 4) + hi2) - m2
        u1 <<= 2
        u2 <<= 2
    return out.reshape(n)


def dequant_q3_k(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 110)
    hmask = arr[:, 0:32]
    qs = arr[:, 32:96]
    sc_b = arr[:, 96:108]
    d = arr[:, 108:110].copy().view(np.float16).astype(np.float32)
    kmask1, kmask2 = 0x03030303, 0x0F0F0F0F
    aux = np.empty((nb, 4), dtype=np.uint32)
    aux[:, :3] = sc_b.copy().view(np.uint32)
    tmp = aux[:, 2].copy()
    aux[:, 2] = ((aux[:, 0] >> 4) & kmask2) | (((tmp >> 4) & kmask1) << 4)
    aux[:, 3] = ((aux[:, 1] >> 4) & kmask2) | (((tmp >> 6) & kmask1) << 4)
    aux[:, 0] = (aux[:, 0] & kmask2) | (((tmp >> 0) & kmask1) << 4)
    aux[:, 1] = (aux[:, 1] & kmask2) | (((tmp >> 2) & kmask1) << 4)
    scales = aux.view(np.int8).astype(np.float32) - 32.0
    out = np.empty((nb, 256), dtype=np.float32)
    is_idx = 0
    m = 1
    for half in range(2):
        q = qs[:, half * 32 : (half + 1) * 32]
        shift = 0
        for j in range(4):
            dl0 = d * scales[:, is_idx : is_idx + 1]
            dl1 = d * scales[:, is_idx + 1 : is_idx + 2]
            is_idx += 2
            q0 = ((q[:, :16] >> shift) & 3).astype(np.int32) - np.where(
                (hmask[:, :16] & m) != 0, 0, 4
            )
            q1 = ((q[:, 16:] >> shift) & 3).astype(np.int32) - np.where(
                (hmask[:, 16:] & m) != 0, 0, 4
            )
            base = half * 128 + j * 32
            out[:, base : base + 16] = dl0 * q0
            out[:, base + 16 : base + 32] = dl1 * q1
            shift += 2
            m <<= 1
    return out.reshape(n)


def dequant_iq4_xs(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 136)
    d = arr[:, 0:2].copy().view(np.float16).astype(np.float32)
    scales_h = arr[:, 2:4].copy().view(np.uint16)
    scales_l = arr[:, 4:8]
    qs = arr[:, 8:136]
    out = np.empty((nb, 256), dtype=np.float32)
    for ib in range(8):
        ls = ((scales_l[:, ib // 2] >> (4 * (ib % 2))) & 0x0F).astype(np.int32) | (
            (((scales_h[:, 0] >> (2 * ib)) & 3).astype(np.int32)) << 4
        )
        dl = d * (ls - 32).reshape(nb, 1)
        q = qs[:, ib * 16 : (ib + 1) * 16]
        out[:, ib * 32 : ib * 32 + 16] = dl * KVALUES_IQ4NL[q & 0x0F]
        out[:, ib * 32 + 16 : ib * 32 + 32] = dl * KVALUES_IQ4NL[q >> 4]
    return out.reshape(n)


# IQ2 tables from llama.cpp ggml-common.h (MIT). Inserted below.

IQ2XXS_GRID = np.array([
    0x0808080808080808, 0x080808080808082b, 0x0808080808081919, 0x0808080808082b08,
    0x0808080808082b2b, 0x0808080808190819, 0x0808080808191908, 0x08080808082b0808,
    0x08080808082b082b, 0x08080808082b2b08, 0x08080808082b2b2b, 0x0808080819080819,
    0x0808080819081908, 0x0808080819190808, 0x0808080819192b08, 0x08080808192b0819,
    0x08080808192b1908, 0x080808082b080808, 0x080808082b08082b, 0x080808082b082b2b,
    0x080808082b2b082b, 0x0808081908080819, 0x0808081908081908, 0x0808081908190808,
    0x0808081908191919, 0x0808081919080808, 0x080808192b081908, 0x080808192b192b08,
    0x0808082b08080808, 0x0808082b0808082b, 0x0808082b082b082b, 0x0808082b2b08082b,
    0x0808190808080819, 0x0808190808081908, 0x0808190808190808, 0x08081908082b0819,
    0x08081908082b1908, 0x0808190819080808, 0x080819081908082b, 0x0808190819082b08,
    0x08081908192b0808, 0x080819082b080819, 0x080819082b081908, 0x080819082b190808,
    0x080819082b2b1908, 0x0808191908080808, 0x080819190808082b, 0x0808191908082b08,
    0x08081919082b0808, 0x080819191908192b, 0x08081919192b2b19, 0x080819192b080808,
    0x080819192b190819, 0x0808192b08082b19, 0x0808192b08190808, 0x0808192b19080808,
    0x0808192b2b081908, 0x0808192b2b2b1908, 0x08082b0808080808, 0x08082b0808081919,
    0x08082b0808082b08, 0x08082b0808191908, 0x08082b08082b2b08, 0x08082b0819080819,
    0x08082b0819081908, 0x08082b0819190808, 0x08082b081919082b, 0x08082b082b082b08,
    0x08082b1908081908, 0x08082b1919080808, 0x08082b2b0808082b, 0x08082b2b08191908,
    0x0819080808080819, 0x0819080808081908, 0x0819080808190808, 0x08190808082b0819,
    0x0819080819080808, 0x08190808192b0808, 0x081908082b081908, 0x081908082b190808,
    0x081908082b191919, 0x0819081908080808, 0x0819081908082b08, 0x08190819082b0808,
    0x0819081919190808, 0x0819081919192b2b, 0x081908192b080808, 0x0819082b082b1908,
    0x0819082b19081919, 0x0819190808080808, 0x0819190808082b08, 0x08191908082b0808,
    0x08191908082b1919, 0x0819190819082b19, 0x081919082b080808, 0x0819191908192b08,
    0x08191919192b082b, 0x0819192b08080808, 0x0819192b0819192b, 0x08192b0808080819,
    0x08192b0808081908, 0x08192b0808190808, 0x08192b0819080808, 0x08192b082b080819,
    0x08192b1908080808, 0x08192b1908081919, 0x08192b192b2b0808, 0x08192b2b19190819,
    0x082b080808080808, 0x082b08080808082b, 0x082b080808082b2b, 0x082b080819081908,
    0x082b0808192b0819, 0x082b08082b080808, 0x082b08082b08082b, 0x082b0819082b2b19,
    0x082b081919082b08, 0x082b082b08080808, 0x082b082b0808082b, 0x082b190808080819,
    0x082b190808081908, 0x082b190808190808, 0x082b190819080808, 0x082b19081919192b,
    0x082b191908080808, 0x082b191919080819, 0x082b1919192b1908, 0x082b192b2b190808,
    0x082b2b0808082b08, 0x082b2b08082b0808, 0x082b2b082b191908, 0x082b2b2b19081908,
    0x1908080808080819, 0x1908080808081908, 0x1908080808190808, 0x1908080808192b08,
    0x19080808082b0819, 0x19080808082b1908, 0x1908080819080808, 0x1908080819082b08,
    0x190808081919192b, 0x19080808192b0808, 0x190808082b080819, 0x190808082b081908,
    0x190808082b190808, 0x1908081908080808, 0x19080819082b0808, 0x19080819192b0819,
    0x190808192b080808, 0x190808192b081919, 0x1908082b08080819, 0x1908082b08190808,
    0x1908082b19082b08, 0x1908082b1919192b, 0x1908082b192b2b08, 0x1908190808080808,
    0x1908190808082b08, 0x19081908082b0808, 0x190819082b080808, 0x190819082b192b19,
    0x190819190819082b, 0x19081919082b1908, 0x1908192b08080808, 0x19082b0808080819,
    0x19082b0808081908, 0x19082b0808190808, 0x19082b0819080808, 0x19082b0819081919,
    0x19082b1908080808, 0x19082b1919192b08, 0x19082b19192b0819, 0x19082b192b08082b,
    0x19082b2b19081919, 0x19082b2b2b190808, 0x1919080808080808, 0x1919080808082b08,
    0x1919080808190819, 0x1919080808192b19, 0x19190808082b0808, 0x191908082b080808,
    0x191908082b082b08, 0x1919081908081908, 0x191908191908082b, 0x191908192b2b1908,
    0x1919082b2b190819, 0x191919082b190808, 0x191919082b19082b, 0x1919191908082b2b,
    0x1919192b08080819, 0x1919192b19191908, 0x19192b0808080808, 0x19192b0808190819,
    0x19192b0808192b19, 0x19192b08192b1908, 0x19192b1919080808, 0x19192b2b08082b08,
    0x192b080808081908, 0x192b080808190808, 0x192b080819080808, 0x192b0808192b2b08,
    0x192b081908080808, 0x192b081919191919, 0x192b082b08192b08, 0x192b082b192b0808,
    0x192b190808080808, 0x192b190808081919, 0x192b191908190808, 0x192b19190819082b,
    0x192b19192b081908, 0x192b2b081908082b, 0x2b08080808080808, 0x2b0808080808082b,
    0x2b08080808082b2b, 0x2b08080819080819, 0x2b0808082b08082b, 0x2b08081908081908,
    0x2b08081908192b08, 0x2b08081919080808, 0x2b08082b08190819, 0x2b08190808080819,
    0x2b08190808081908, 0x2b08190808190808, 0x2b08190808191919, 0x2b08190819080808,
    0x2b081908192b0808, 0x2b08191908080808, 0x2b0819191908192b, 0x2b0819192b191908,
    0x2b08192b08082b19, 0x2b08192b19080808, 0x2b08192b192b0808, 0x2b082b080808082b,
    0x2b082b1908081908, 0x2b082b2b08190819, 0x2b19080808081908, 0x2b19080808190808,
    0x2b190808082b1908, 0x2b19080819080808, 0x2b1908082b2b0819, 0x2b1908190819192b,
    0x2b1908192b080808, 0x2b19082b19081919, 0x2b19190808080808, 0x2b191908082b082b,
    0x2b19190819081908, 0x2b19191919190819, 0x2b192b082b080819, 0x2b192b19082b0808,
    0x2b2b08080808082b, 0x2b2b080819190808, 0x2b2b08082b081919, 0x2b2b081908082b19,
    0x2b2b082b08080808, 0x2b2b190808192b08, 0x2b2b2b0819190808, 0x2b2b2b1908081908,
], dtype=np.uint64).view(np.uint8).reshape(256, 8)

IQ2XS_GRID = np.array([
    0x0808080808080808, 0x080808080808082b, 0x0808080808081919, 0x0808080808082b08,
    0x0808080808082b2b, 0x0808080808190819, 0x0808080808191908, 0x080808080819192b,
    0x0808080808192b19, 0x08080808082b0808, 0x08080808082b082b, 0x08080808082b1919,
    0x08080808082b2b08, 0x0808080819080819, 0x0808080819081908, 0x080808081908192b,
    0x0808080819082b19, 0x0808080819190808, 0x080808081919082b, 0x0808080819191919,
    0x0808080819192b08, 0x08080808192b0819, 0x08080808192b1908, 0x080808082b080808,
    0x080808082b08082b, 0x080808082b081919, 0x080808082b082b08, 0x080808082b190819,
    0x080808082b191908, 0x080808082b192b19, 0x080808082b2b0808, 0x0808081908080819,
    0x0808081908081908, 0x080808190808192b, 0x0808081908082b19, 0x0808081908190808,
    0x080808190819082b, 0x0808081908191919, 0x0808081908192b08, 0x0808081908192b2b,
    0x08080819082b0819, 0x08080819082b1908, 0x0808081919080808, 0x080808191908082b,
    0x0808081919081919, 0x0808081919082b08, 0x0808081919190819, 0x0808081919191908,
    0x08080819192b0808, 0x08080819192b2b08, 0x080808192b080819, 0x080808192b081908,
    0x080808192b190808, 0x0808082b08080808, 0x0808082b0808082b, 0x0808082b08081919,
    0x0808082b08082b08, 0x0808082b08190819, 0x0808082b08191908, 0x0808082b082b0808,
    0x0808082b19080819, 0x0808082b19081908, 0x0808082b19190808, 0x0808082b19191919,
    0x0808082b2b080808, 0x0808082b2b082b2b, 0x0808190808080819, 0x0808190808081908,
    0x080819080808192b, 0x0808190808082b19, 0x0808190808190808, 0x080819080819082b,
    0x0808190808191919, 0x0808190808192b08, 0x08081908082b0819, 0x08081908082b1908,
    0x0808190819080808, 0x080819081908082b, 0x0808190819081919, 0x0808190819082b08,
    0x0808190819190819, 0x0808190819191908, 0x080819081919192b, 0x08081908192b0808,
    0x080819082b080819, 0x080819082b081908, 0x080819082b190808, 0x0808191908080808,
    0x080819190808082b, 0x0808191908081919, 0x0808191908082b08, 0x0808191908190819,
    0x0808191908191908, 0x08081919082b0808, 0x0808191919080819, 0x0808191919081908,
    0x0808191919190808, 0x08081919192b0819, 0x080819192b080808, 0x0808192b08080819,
    0x0808192b08081908, 0x0808192b08190808, 0x0808192b082b192b, 0x0808192b19080808,
    0x0808192b1908082b, 0x0808192b2b081908, 0x08082b0808080808, 0x08082b080808082b,
    0x08082b0808081919, 0x08082b0808082b08, 0x08082b0808082b2b, 0x08082b0808190819,
    0x08082b0808191908, 0x08082b08082b0808, 0x08082b08082b1919, 0x08082b0819080819,
    0x08082b0819081908, 0x08082b0819190808, 0x08082b0819192b08, 0x08082b082b080808,
    0x08082b082b2b0808, 0x08082b082b2b2b2b, 0x08082b1908080819, 0x08082b1908081908,
    0x08082b1908190808, 0x08082b1919080808, 0x08082b192b080819, 0x08082b192b082b19,
    0x08082b2b08080808, 0x08082b2b082b0808, 0x08082b2b082b2b08, 0x08082b2b2b19192b,
    0x08082b2b2b2b0808, 0x0819080808080819, 0x0819080808081908, 0x081908080808192b,
    0x0819080808082b19, 0x0819080808190808, 0x081908080819082b, 0x0819080808191919,
    0x0819080808192b08, 0x08190808082b0819, 0x08190808082b1908, 0x0819080819080808,
    0x081908081908082b, 0x0819080819081919, 0x0819080819082b08, 0x0819080819190819,
    0x0819080819191908, 0x08190808192b0808, 0x08190808192b2b2b, 0x081908082b080819,
    0x081908082b081908, 0x081908082b190808, 0x0819081908080808, 0x081908190808082b,
    0x0819081908081919, 0x0819081908082b08, 0x0819081908190819, 0x0819081908191908,
    0x08190819082b0808, 0x0819081919080819, 0x0819081919081908, 0x0819081919190808,
    0x081908192b080808, 0x081908192b191908, 0x081908192b19192b, 0x0819082b08080819,
    0x0819082b08081908, 0x0819082b0808192b, 0x0819082b08190808, 0x0819082b19080808,
    0x0819082b192b0808, 0x0819190808080808, 0x081919080808082b, 0x0819190808081919,
    0x0819190808082b08, 0x0819190808190819, 0x0819190808191908, 0x08191908082b0808,
    0x0819190819080819, 0x0819190819081908, 0x0819190819082b19, 0x0819190819190808,
    0x08191908192b1908, 0x081919082b080808, 0x0819191908080819, 0x0819191908081908,
    0x0819191908190808, 0x0819191919080808, 0x0819192b08080808, 0x0819192b08191908,
    0x0819192b19082b19, 0x08192b0808080819, 0x08192b0808081908, 0x08192b0808190808,
    0x08192b080819082b, 0x08192b0819080808, 0x08192b0819191908, 0x08192b082b08192b,
    0x08192b1908080808, 0x08192b1908081919, 0x08192b19192b192b, 0x08192b2b19190819,
    0x08192b2b2b2b2b19, 0x082b080808080808, 0x082b08080808082b, 0x082b080808081919,
    0x082b080808082b08, 0x082b080808082b2b, 0x082b080808190819, 0x082b080808191908,
    0x082b0808082b0808, 0x082b080819080819, 0x082b080819081908, 0x082b080819190808,
    0x082b08082b080808, 0x082b08082b2b0808, 0x082b081908080819, 0x082b081908081908,
    0x082b081908190808, 0x082b081919080808, 0x082b081919082b08, 0x082b0819192b1919,
    0x082b082b08080808, 0x082b082b082b082b, 0x082b082b2b080808, 0x082b082b2b2b2b08,
    0x082b190808080819, 0x082b190808081908, 0x082b190808190808, 0x082b1908082b2b19,
    0x082b190819080808, 0x082b191908080808, 0x082b191919080819, 0x082b19191919082b,
    0x082b19192b192b19, 0x082b192b08080819, 0x082b192b08192b2b, 0x082b192b2b2b192b,
    0x082b2b0808080808, 0x082b2b0808082b08, 0x082b2b0808082b2b, 0x082b2b08082b0808,
    0x082b2b0819191919, 0x082b2b082b082b08, 0x082b2b082b2b082b, 0x082b2b19192b2b08,
    0x082b2b192b190808, 0x082b2b2b08082b08, 0x082b2b2b082b0808, 0x082b2b2b2b08082b,
    0x082b2b2b2b082b08, 0x082b2b2b2b082b2b, 0x1908080808080819, 0x1908080808081908,
    0x190808080808192b, 0x1908080808082b19, 0x1908080808190808, 0x190808080819082b,
    0x1908080808191919, 0x1908080808192b08, 0x19080808082b0819, 0x19080808082b1908,
    0x1908080819080808, 0x190808081908082b, 0x1908080819081919, 0x1908080819082b08,
    0x1908080819082b2b, 0x1908080819190819, 0x1908080819191908, 0x19080808192b0808,
    0x19080808192b1919, 0x190808082b080819, 0x190808082b081908, 0x190808082b190808,
    0x1908081908080808, 0x190808190808082b, 0x1908081908081919, 0x1908081908082b08,
    0x1908081908190819, 0x1908081908191908, 0x19080819082b0808, 0x1908081919080819,
    0x1908081919081908, 0x1908081919190808, 0x190808192b080808, 0x190808192b081919,
    0x190808192b2b082b, 0x1908082b08080819, 0x1908082b08081908, 0x1908082b08190808,
    0x1908082b0819082b, 0x1908082b082b2b19, 0x1908082b19080808, 0x1908190808080808,
    0x190819080808082b, 0x1908190808081919, 0x1908190808082b08, 0x1908190808190819,
    0x1908190808191908, 0x1908190808192b19, 0x19081908082b0808, 0x1908190819080819,
    0x1908190819081908, 0x1908190819190808, 0x190819082b080808, 0x190819082b191908,
    0x1908191908080819, 0x1908191908081908, 0x1908191908190808, 0x19081919082b1908,
    0x1908191919080808, 0x190819192b192b2b, 0x1908192b08080808, 0x1908192b08082b2b,
    0x1908192b19081908, 0x1908192b19190808, 0x19082b0808080819, 0x19082b0808081908,
    0x19082b0808190808, 0x19082b0819080808, 0x19082b0819081919, 0x19082b0819191908,
    0x19082b08192b082b, 0x19082b1908080808, 0x19082b1908190819, 0x19082b1919081908,
    0x19082b1919190808, 0x19082b19192b2b19, 0x19082b2b08081908, 0x1919080808080808,
    0x191908080808082b, 0x1919080808081919, 0x1919080808082b08, 0x1919080808190819,
    0x1919080808191908, 0x19190808082b0808, 0x19190808082b2b08, 0x1919080819080819,
    0x1919080819081908, 0x1919080819190808, 0x191908082b080808, 0x1919081908080819,
    0x1919081908081908, 0x1919081908190808, 0x1919081908191919, 0x1919081919080808,
    0x191908191908082b, 0x1919082b08080808, 0x1919082b19081908, 0x1919082b2b2b2b2b,
    0x1919190808080819, 0x1919190808081908, 0x1919190808190808, 0x19191908082b0819,
    0x1919190819080808, 0x19191908192b0808, 0x191919082b080819, 0x191919082b2b0819,
    0x1919191908080808, 0x1919191908082b08, 0x191919192b080808, 0x191919192b082b08,
    0x1919192b082b0819, 0x1919192b192b2b08, 0x1919192b2b2b0819, 0x19192b0808080808,
    0x19192b0808191908, 0x19192b0819080819, 0x19192b0819190808, 0x19192b082b192b19,
    0x19192b1908192b2b, 0x19192b1919080808, 0x19192b191908082b, 0x19192b2b2b081919,
    0x192b080808080819, 0x192b080808081908, 0x192b080808190808, 0x192b080819080808,
    0x192b080819191908, 0x192b0808192b082b, 0x192b08082b08192b, 0x192b08082b2b2b19,
    0x192b081908080808, 0x192b082b082b1908, 0x192b082b19082b2b, 0x192b082b2b19082b,
    0x192b190808080808, 0x192b19080819192b, 0x192b191908190808, 0x192b191919080808,
    0x192b191919081919, 0x192b19192b2b1908, 0x192b2b0808080819, 0x192b2b08192b2b2b,
    0x192b2b19082b1919, 0x192b2b2b0808192b, 0x192b2b2b19191908, 0x192b2b2b192b082b,
    0x2b08080808080808, 0x2b0808080808082b, 0x2b08080808081919, 0x2b08080808082b08,
    0x2b08080808190819, 0x2b08080808191908, 0x2b080808082b0808, 0x2b080808082b2b2b,
    0x2b08080819080819, 0x2b08080819081908, 0x2b08080819190808, 0x2b0808082b080808,
    0x2b0808082b08082b, 0x2b0808082b2b2b08, 0x2b0808082b2b2b2b, 0x2b08081908080819,
    0x2b08081908081908, 0x2b0808190808192b, 0x2b08081908190808, 0x2b08081919080808,
    0x2b08081919190819, 0x2b08081919192b19, 0x2b08082b08080808, 0x2b08082b082b0808,
    0x2b08082b2b080808, 0x2b08082b2b08082b, 0x2b08082b2b2b0808, 0x2b08082b2b2b2b08,
    0x2b08190808080819, 0x2b08190808081908, 0x2b08190808190808, 0x2b0819080819082b,
    0x2b08190808191919, 0x2b08190819080808, 0x2b081908192b0808, 0x2b0819082b082b19,
    0x2b08191908080808, 0x2b08191919081908, 0x2b0819192b2b1919, 0x2b08192b08192b08,
    0x2b08192b192b2b2b, 0x2b082b0808080808, 0x2b082b0808082b08, 0x2b082b08082b1919,
    0x2b082b0819192b2b, 0x2b082b082b080808, 0x2b082b082b08082b, 0x2b082b082b2b2b08,
    0x2b082b190808192b, 0x2b082b2b082b082b, 0x2b082b2b2b080808, 0x2b082b2b2b082b08,
    0x2b082b2b2b19192b, 0x2b082b2b2b2b2b08, 0x2b19080808080819, 0x2b19080808081908,
    0x2b19080808190808, 0x2b19080819080808, 0x2b1908081919192b, 0x2b1908082b081908,
    0x2b19081908080808, 0x2b190819082b082b, 0x2b190819192b1908, 0x2b19082b1919192b,
    0x2b19082b2b082b19, 0x2b19190808080808, 0x2b19190808081919, 0x2b19190819081908,
    0x2b19190819190808, 0x2b19190819192b08, 0x2b191919082b2b19, 0x2b1919192b190808,
    0x2b1919192b19082b, 0x2b19192b19080819, 0x2b192b0819190819, 0x2b192b082b2b192b,
    0x2b192b1919082b19, 0x2b192b2b08191919, 0x2b192b2b192b0808, 0x2b2b080808080808,
    0x2b2b08080808082b, 0x2b2b080808082b08, 0x2b2b080808082b2b, 0x2b2b0808082b0808,
    0x2b2b0808082b2b2b, 0x2b2b08082b2b0808, 0x2b2b081919190819, 0x2b2b081919192b19,
    0x2b2b08192b2b192b, 0x2b2b082b08080808, 0x2b2b082b0808082b, 0x2b2b082b08082b08,
    0x2b2b082b082b2b2b, 0x2b2b082b2b080808, 0x2b2b082b2b2b0808, 0x2b2b190819080808,
    0x2b2b19082b191919, 0x2b2b192b192b1919, 0x2b2b192b2b192b08, 0x2b2b2b0808082b2b,
    0x2b2b2b08082b0808, 0x2b2b2b08082b082b, 0x2b2b2b08082b2b08, 0x2b2b2b082b2b0808,
    0x2b2b2b082b2b2b08, 0x2b2b2b1908081908, 0x2b2b2b192b081908, 0x2b2b2b192b08192b,
    0x2b2b2b2b082b2b08, 0x2b2b2b2b082b2b2b, 0x2b2b2b2b2b190819, 0x2b2b2b2b2b2b2b2b,
], dtype=np.uint64).view(np.uint8).reshape(512, 8)

KSIGNS_IQ2XS = np.array([
    0, 129, 130, 3, 132, 5, 6, 135, 136, 9, 10, 139, 12, 141, 142, 15,
    144, 17, 18, 147, 20, 149, 150, 23, 24, 153, 154, 27, 156, 29, 30, 159,
    160, 33, 34, 163, 36, 165, 166, 39, 40, 169, 170, 43, 172, 45, 46, 175,
    48, 177, 178, 51, 180, 53, 54, 183, 184, 57, 58, 187, 60, 189, 190, 63,
    192, 65, 66, 195, 68, 197, 198, 71, 72, 201, 202, 75, 204, 77, 78, 207,
    80, 209, 210, 83, 212, 85, 86, 215, 216, 89, 90, 219, 92, 221, 222, 95,
    96, 225, 226, 99, 228, 101, 102, 231, 232, 105, 106, 235, 108, 237, 238, 111,
    240, 113, 114, 243, 116, 245, 246, 119, 120, 249, 250, 123, 252, 125, 126, 255,
], dtype=np.uint8)


def dequant_iq2_xxs(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 66)
    d = arr[:, 0:2].copy().view(np.float16).astype(np.float32).reshape(nb)
    qs = arr[:, 2:66].reshape(nb, 8, 8)
    grid_idx = qs[:, :, 0:4]
    packed = np.ascontiguousarray(qs[:, :, 4:8]).view(np.uint32).reshape(nb, 8)
    db = d[:, None] * (0.5 + ((packed >> 28) & 0xF).astype(np.float32)) * 0.25
    signs_idx = np.stack([(packed >> (7 * l)) & 127 for l in range(4)], axis=-1)
    grid = IQ2XXS_GRID[grid_idx].astype(np.float32)
    signs = KSIGNS_IQ2XS[signs_idx]
    sign = np.where((signs[..., None] & KMASK_IQ2XS) != 0, np.float32(-1), np.float32(1))
    vals = db[:, :, None, None] * grid * sign
    return vals.reshape(n)


def dequant_iq2_xs(raw: bytes, n: int) -> np.ndarray:
    nb = n // 256
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(nb, 74)
    d = arr[:, 0:2].copy().view(np.float16).astype(np.float32).reshape(nb)
    qs = np.ascontiguousarray(arr[:, 2:66]).view(np.uint16).reshape(nb, 8, 4)
    scales = arr[:, 66:74]
    grid_idx = qs & 511
    signs_idx = qs >> 9
    db0 = d[:, None] * (0.5 + (scales & 0xF).astype(np.float32)) * 0.25
    db1 = d[:, None] * (0.5 + (scales >> 4).astype(np.float32)) * 0.25
    db = np.stack([db0, db0, db1, db1], axis=-1)  # l/2 for l=0..3
    grid = IQ2XS_GRID[grid_idx].astype(np.float32)
    signs = KSIGNS_IQ2XS[signs_idx]
    sign = np.where((signs[..., None] & KMASK_IQ2XS) != 0, np.float32(-1), np.float32(1))
    vals = db[..., None] * grid * sign
    return vals.reshape(n)


DEQUANT = {
    "F32": dequant_f32,
    "F16": dequant_f16,
    "BF16": dequant_bf16,
    "Q8_0": dequant_q8_0,
    "Q3_K": dequant_q3_k,
    "Q4_K": dequant_q4_k,
    "Q5_K": dequant_q5_k,
    "Q6_K": dequant_q6_k,
    "IQ4_XS": dequant_iq4_xs,
    "IQ2_XXS": dequant_iq2_xxs,
    "IQ2_XS": dequant_iq2_xs,
}


# ---------------------------------------------------------------------------
# GGML reference quantizers (llama.cpp ref paths, float32)
# ---------------------------------------------------------------------------

F32 = np.float32
GROUP_MAX_EPS = F32(1e-15)
_IQ4_MID = (F32(0.5) * (KVALUES_IQ4NL[:-1] + KVALUES_IQ4NL[1:])).astype(F32)


def nearest_int(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=F32)
    val = np.ascontiguousarray(x + F32(12582912.0))
    bits = val.view(np.int32)
    return (bits & np.int32(0x007FFFFF)) - np.int32(0x00400000)


def _f16_store(x: np.ndarray) -> np.ndarray:
    return np.asarray(x, dtype=F32).astype(np.float16)


def make_q3_quants(X: np.ndarray, nmax: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """X: (G, n) float32. Returns scales (G,) and L (G, n) in 0..2*nmax-1."""
    X = np.asarray(X, dtype=F32)
    G, n = X.shape
    ax = np.abs(X)
    idx = np.argmax(ax, axis=1)
    rows = np.arange(G)
    amax = ax[rows, idx]
    maxv = X[rows, idx]
    L = np.zeros((G, n), dtype=np.int32)
    scales = np.zeros(G, dtype=F32)
    active = amax >= GROUP_MAX_EPS
    if not np.any(active):
        return scales, L.astype(np.int8)
    iscale = np.zeros(G, dtype=F32)
    iscale[active] = F32(-nmax) / maxv[active]
    l = nearest_int(iscale[:, None] * X)
    l = np.clip(l, -nmax, nmax - 1)
    w = X * X
    lf = l.astype(F32)
    sumlx = np.zeros(G, dtype=F32)
    suml2 = np.zeros(G, dtype=F32)
    for i in range(n):
        sumlx += w[:, i] * X[:, i] * lf[:, i]
        suml2 += w[:, i] * lf[:, i] * lf[:, i]
    L[:] = l
    for _ in range(5):
        changed = np.zeros(G, dtype=bool)
        for i in range(n):
            wi = w[:, i]
            slx = sumlx - wi * X[:, i] * L[:, i].astype(F32)
            sl2 = suml2 - wi * L[:, i].astype(F32) * L[:, i].astype(F32)
            safe = slx > 0
            ratio = np.zeros(G, dtype=F32)
            np.divide(X[:, i] * sl2, slx, out=ratio, where=safe)
            new_l = nearest_int(ratio)
            new_l = np.clip(new_l, -nmax, nmax - 1)
            cand = active & safe & (new_l != L[:, i])
            slx2 = slx + wi * X[:, i] * new_l.astype(F32)
            sl2_2 = sl2 + wi * new_l.astype(F32) * new_l.astype(F32)
            accept = (
                cand
                & (sl2_2 > 0)
                & (slx2 * slx2 * suml2 > sumlx * sumlx * sl2_2)
            )
            if np.any(accept):
                L[accept, i] = new_l[accept]
                sumlx[accept] = slx2[accept]
                suml2[accept] = sl2_2[accept]
                changed[accept] = True
        if not np.any(changed):
            break
    scales[active] = np.where(suml2[active] > 0, sumlx[active] / suml2[active], F32(0))
    L[active] += nmax
    L[~active] = 0
    return scales, L.astype(np.int8)


def make_qx_quants(X: np.ndarray, nmax: int, rmse_type: int = 1) -> tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=F32)
    G, n = X.shape
    ax = np.abs(X)
    idx = np.argmax(ax, axis=1)
    rows = np.arange(G)
    amax = ax[rows, idx]
    maxv = X[rows, idx]
    L = np.zeros((G, n), dtype=np.int32)
    scales = np.zeros(G, dtype=F32)
    active = amax >= GROUP_MAX_EPS
    if not np.any(active):
        return scales, L.astype(np.int8)
    iscale = np.zeros(G, dtype=F32)
    iscale[active] = F32(-nmax) / maxv[active]
    l = np.clip(nearest_int(iscale[:, None] * X), -nmax, nmax - 1)
    if rmse_type == 1:
        w = X * X
    elif rmse_type == 2:
        w = np.ones_like(X)
    elif rmse_type == 3:
        w = np.abs(X)
    else:
        w = np.sqrt(np.abs(X))
    lf = l.astype(F32)
    sumlx = np.zeros(G, dtype=F32)
    suml2 = np.zeros(G, dtype=F32)
    for i in range(n):
        sumlx += w[:, i] * X[:, i] * lf[:, i]
        suml2 += w[:, i] * lf[:, i] * lf[:, i]
    scale = np.zeros(G, dtype=F32)
    scale[active] = np.where(suml2[active] != 0, sumlx[active] / suml2[active], F32(0))
    best = scale * sumlx
    L[:] = l + nmax
    for is_ in range(-9, 10):
        if is_ == 0:
            continue
        iscale_t = np.zeros(G, dtype=F32)
        iscale_t[active] = -(F32(nmax) + F32(0.1) * F32(is_)) / maxv[active]
        lt = np.clip(nearest_int(iscale_t[:, None] * X), -nmax, nmax - 1)
        ltf = lt.astype(F32)
        slx = np.zeros(G, dtype=F32)
        sl2 = np.zeros(G, dtype=F32)
        for i in range(n):
            slx += w[:, i] * X[:, i] * ltf[:, i]
            sl2 += w[:, i] * ltf[:, i] * ltf[:, i]
        better = active & (sl2 > 0) & (slx * slx > best * sl2)
        if np.any(better):
            L[better] = lt[better] + nmax
            scale[better] = slx[better] / sl2[better]
            best[better] = scale[better] * slx[better]
    scales[active] = scale[active]
    L[~active] = 0
    return scales, L.astype(np.int8)


def make_qkx2_quants(
    X: np.ndarray,
    weights: np.ndarray,
    nmax: int,
    rmin: float,
    rdelta: float,
    nstep: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=F32)
    weights = np.asarray(weights, dtype=F32)
    G, n = X.shape
    minv = X[:, 0].astype(F32).copy()
    maxv = X[:, 0].astype(F32).copy()
    sum_w = weights[:, 0].astype(F32).copy()
    sum_x = (sum_w * X[:, 0]).astype(F32)
    for i in range(1, n):
        minv = np.minimum(minv, X[:, i])
        maxv = np.maximum(maxv, X[:, i])
        sum_w += weights[:, i]
        sum_x += weights[:, i] * X[:, i]
    minv = np.minimum(minv, F32(0))
    L = np.zeros((G, n), dtype=np.int32)
    scales = np.zeros(G, dtype=F32)
    mins = np.zeros(G, dtype=F32)
    same = maxv == minv
    mins[same] = -minv[same]
    mins = np.where(mins == 0, F32(0), mins)
    active = ~same
    if not np.any(active):
        return scales, L.astype(np.uint8), mins
    span = maxv - minv
    iscale = np.zeros(G, dtype=F32)
    iscale[active] = F32(nmax) / span[active]
    scale = np.zeros(G, dtype=F32)
    scale[active] = F32(1) / iscale[active]
    l0 = np.clip(nearest_int(iscale[:, None] * (X - minv[:, None])), 0, nmax)
    diff = scale[:, None] * l0.astype(F32) + minv[:, None] - X
    best_error = np.zeros(G, dtype=F32)
    err = weights * diff * diff
    for i in range(n):
        best_error += err[:, i]
    L[:] = l0
    cur_min = minv.copy()
    for is_ in range(nstep + 1):
        # llama.cpp updates min when a trial wins, so later steps use the new span.
        span_t = maxv - cur_min
        iscale_t = np.zeros(G, dtype=F32)
        ok_span = active & (span_t != 0)
        iscale_t[ok_span] = (F32(rmin) + F32(rdelta) * F32(is_) + F32(nmax)) / span_t[ok_span]
        lt = np.clip(nearest_int(iscale_t[:, None] * (X - cur_min[:, None])), 0, nmax)
        ltf = lt.astype(F32)
        sum_l = np.zeros(G, dtype=F32)
        sum_l2 = np.zeros(G, dtype=F32)
        sum_xl = np.zeros(G, dtype=F32)
        for i in range(n):
            wi = weights[:, i]
            sum_l += wi * ltf[:, i]
            sum_l2 += wi * ltf[:, i] * ltf[:, i]
            sum_xl += wi * ltf[:, i] * X[:, i]
        D = sum_w * sum_l2 - sum_l * sum_l
        ok = active & (D > 0)
        this_scale = np.zeros(G, dtype=F32)
        this_min = np.zeros(G, dtype=F32)
        np.divide(sum_w * sum_xl - sum_x * sum_l, D, out=this_scale, where=ok)
        np.divide(sum_l2 * sum_x - sum_l * sum_xl, D, out=this_min, where=ok)
        pos = ok & (this_min > 0)
        this_min[pos] = 0
        np.divide(sum_xl, sum_l2, out=this_scale, where=pos & (sum_l2 != 0))
        diff = this_scale[:, None] * ltf + this_min[:, None] - X
        cur_error = np.zeros(G, dtype=F32)
        err = weights * diff * diff
        for i in range(n):
            cur_error += err[:, i]
        better = ok & (cur_error < best_error)
        if np.any(better):
            L[better] = lt[better]
            best_error[better] = cur_error[better]
            scale[better] = this_scale[better]
            cur_min[better] = this_min[better]
    scales[active] = scale[active]
    mins[active] = -cur_min[active]
    # C compares min > max_min, so a -0 super-min stays +0.
    scales = np.where(scales == 0, F32(0), scales)
    mins = np.where(mins == 0, F32(0), mins)
    L[same] = 0
    return scales, L.astype(np.uint8), mins


def quantize_q8_0(x: np.ndarray) -> bytes:
    x = np.ascontiguousarray(x, dtype=F32).reshape(-1, 32)
    amax = np.max(np.abs(x), axis=1)
    d = amax / F32(127)
    id_ = np.zeros_like(d)
    np.divide(F32(1), d, out=id_, where=d != 0)
    # roundf: halfway away from zero
    scaled = x * id_[:, None]
    qs = np.copysign(np.floor(np.abs(scaled) + F32(0.5)), scaled).astype(np.int8)
    d16 = _f16_store(d)
    out = np.empty((x.shape[0], 34), dtype=np.uint8)
    out[:, 0:2] = d16.view(np.uint8).reshape(-1, 2)
    out[:, 2:34] = qs.view(np.uint8)
    return out.tobytes()


def _pack_k4_scales(scales: np.ndarray, mins: np.ndarray, max_scale: np.ndarray, max_min: np.ndarray) -> np.ndarray:
    nb = scales.shape[0]
    inv_scale = np.zeros(nb, dtype=F32)
    inv_min = np.zeros(nb, dtype=F32)
    np.divide(F32(63), max_scale, out=inv_scale, where=max_scale > 0)
    np.divide(F32(63), max_min, out=inv_min, where=max_min > 0)
    ls = np.minimum(63, nearest_int(inv_scale[:, None] * scales)).astype(np.uint8)
    lm = np.minimum(63, nearest_int(inv_min[:, None] * mins)).astype(np.uint8)
    sc = np.zeros((nb, 12), dtype=np.uint8)
    sc[:, 0:4] = ls[:, 0:4]
    sc[:, 4:8] = lm[:, 0:4]
    for j in range(4, 8):
        sc[:, j + 4] = (ls[:, j] & 0xF) | ((lm[:, j] & 0xF) << 4)
        sc[:, j - 4] |= (ls[:, j] >> 4) << 6
        sc[:, j] |= (lm[:, j] >> 4) << 6
    return sc


def _get_scale_min_k4(sc: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    nb = sc.shape[0]
    scales = np.empty((nb, 8), dtype=np.uint8)
    mins = np.empty((nb, 8), dtype=np.uint8)
    for j in range(4):
        scales[:, j] = sc[:, j] & 63
        mins[:, j] = sc[:, j + 4] & 63
    for j in range(4, 8):
        scales[:, j] = (sc[:, j + 4] & 0xF) | ((sc[:, j - 4] >> 6) << 4)
        mins[:, j] = (sc[:, j + 4] >> 4) | ((sc[:, j] >> 6) << 4)
    return scales, mins


def quantize_q3_k(x: np.ndarray) -> bytes:
    x = np.ascontiguousarray(x, dtype=F32).reshape(-1, 256)
    nb = x.shape[0]
    groups = x.reshape(nb * 16, 16)
    scales, L = make_q3_quants(groups, 4)
    scales = scales.reshape(nb, 16)
    L = L.reshape(nb, 256).astype(np.int32)
    ax = np.abs(scales)
    idx = np.argmax(ax, axis=1)
    rows = np.arange(nb)
    amax = ax[rows, idx]
    max_scale = scales[rows, idx]
    sc_bytes = np.zeros((nb, 12), dtype=np.uint8)
    d = np.zeros(nb, dtype=F32)
    active = max_scale != 0
    # C uses `if (max_scale)` which is true for negative scales too.
    iscale = np.zeros(nb, dtype=F32)
    iscale[active] = F32(-32) / max_scale[active]
    for j in range(16):
        l = nearest_int(iscale * scales[:, j])
        l = np.clip(l, -32, 31) + 32
        if j < 8:
            sc_bytes[active, j] = (l[active] & 0xF).astype(np.uint8)
        else:
            sc_bytes[active, j - 8] |= ((l[active] & 0xF) << 4).astype(np.uint8)
        hi = l >> 4
        sc_bytes[active, j % 4 + 8] |= (hi[active] << (2 * (j // 4))).astype(np.uint8)
    d[active] = F32(1) / iscale[active]
    d16 = _f16_store(d)
    d_f = d16.astype(F32)
    # unpack 6-bit scales the same way the ref does
    sc = np.empty((nb, 16), dtype=np.int32)
    for j in range(16):
        lo = sc_bytes[:, j] & 0xF if j < 8 else sc_bytes[:, j - 8] >> 4
        hi = (sc_bytes[:, 8 + j % 4] >> (2 * (j // 4))) & 3
        sc[:, j] = (lo | (hi << 4)).astype(np.int32) - 32
    dd = d_f[:, None] * sc.astype(F32)
    for j in range(16):
        use = dd[:, j] != 0
        if not np.any(use):
            continue
        q = nearest_int(x[use, 16 * j : 16 * j + 16] / dd[use, j][:, None])
        q = np.clip(q, -4, 3) + 4
        L[use, 16 * j : 16 * j + 16] = q
    hmask = np.zeros((nb, 32), dtype=np.uint8)
    high = L > 3
    L = np.where(high, L - 4, L)
    for bit in range(8):
        hmask |= high[:, bit * 32 : (bit + 1) * 32].astype(np.uint8) << bit
    qs = np.zeros((nb, 64), dtype=np.uint8)
    for half in range(2):
        base = half * 128
        for l in range(32):
            qs[:, half * 32 + l] = (
                L[:, base + l]
                | (L[:, base + l + 32] << 2)
                | (L[:, base + l + 64] << 4)
                | (L[:, base + l + 96] << 6)
            ).astype(np.uint8)
    out = np.empty((nb, 110), dtype=np.uint8)
    out[:, 0:32] = hmask
    out[:, 32:96] = qs
    out[:, 96:108] = sc_bytes
    out[:, 108:110] = d16.view(np.uint8).reshape(nb, 2)
    return out.tobytes()


def _quant_k4_or_k5(x: np.ndarray, nmax: int, rmin: float, nstep: int, qmax: int, five: bool) -> bytes:
    x = np.ascontiguousarray(x, dtype=F32).reshape(-1, 256)
    nb = x.shape[0]
    sub = x.reshape(nb * 8, 32)
    sum_x2 = np.zeros(sub.shape[0], dtype=F32)
    for l in range(32):
        sum_x2 += sub[:, l] * sub[:, l]
    av = np.sqrt(sum_x2 / F32(32)).astype(F32)
    weights = av[:, None] + np.abs(sub)
    scales, L, mins = make_qkx2_quants(sub, weights, nmax, rmin, 0.1, nstep)
    scales = scales.reshape(nb, 8)
    mins = mins.reshape(nb, 8)
    L = L.reshape(nb, 256).astype(np.int32)
    max_scale = scales.max(axis=1)
    max_min = mins.max(axis=1)
    sc_bytes = _pack_k4_scales(scales, mins, max_scale, max_min)
    d16 = _f16_store(max_scale / F32(63))
    dmin16 = _f16_store(max_min / F32(63))
    d = d16.astype(F32)
    dmin = dmin16.astype(F32)
    sc_u, m_u = _get_scale_min_k4(sc_bytes)
    for j in range(8):
        dd = d * sc_u[:, j].astype(F32)
        dm = dmin * m_u[:, j].astype(F32)
        use = dd != 0
        if not np.any(use):
            continue
        q = nearest_int((x[use, 32 * j : 32 * j + 32] + dm[use, None]) / dd[use, None])
        L[use, 32 * j : 32 * j + 32] = np.clip(q, 0, qmax)
    if not five:
        qs = np.zeros((nb, 128), dtype=np.uint8)
        for j in range(4):
            qs[:, j * 32 : (j + 1) * 32] = (
                L[:, j * 64 : j * 64 + 32] | (L[:, j * 64 + 32 : j * 64 + 64] << 4)
            ).astype(np.uint8)
        out = np.empty((nb, 144), dtype=np.uint8)
        out[:, 0:2] = d16.view(np.uint8).reshape(nb, 2)
        out[:, 2:4] = dmin16.view(np.uint8).reshape(nb, 2)
        out[:, 4:16] = sc_bytes
        out[:, 16:144] = qs
        return out.tobytes()
    qh = np.zeros((nb, 32), dtype=np.uint8)
    ql = np.zeros((nb, 128), dtype=np.uint8)
    m1, m2 = 1, 2
    for n0, j0 in ((0, 0), (64, 1), (128, 2), (192, 3)):
        hi1 = L[:, n0 : n0 + 32] > 15
        hi2 = L[:, n0 + 32 : n0 + 64] > 15
        qh |= (hi1.astype(np.uint8) * m1) | (hi2.astype(np.uint8) * m2)
        l1 = np.where(hi1, L[:, n0 : n0 + 32] - 16, L[:, n0 : n0 + 32])
        l2 = np.where(hi2, L[:, n0 + 32 : n0 + 64] - 16, L[:, n0 + 32 : n0 + 64])
        ql[:, j0 * 32 : (j0 + 1) * 32] = (l1 | (l2 << 4)).astype(np.uint8)
        m1 <<= 2
        m2 <<= 2
    out = np.empty((nb, 176), dtype=np.uint8)
    out[:, 0:2] = d16.view(np.uint8).reshape(nb, 2)
    out[:, 2:4] = dmin16.view(np.uint8).reshape(nb, 2)
    out[:, 4:16] = sc_bytes
    out[:, 16:48] = qh
    out[:, 48:176] = ql
    return out.tobytes()


def quantize_q4_k(x: np.ndarray) -> bytes:
    return _quant_k4_or_k5(x, 15, -1.0, 20, 15, False)


def quantize_q5_k(x: np.ndarray) -> bytes:
    return _quant_k4_or_k5(x, 31, -0.5, 15, 31, True)


def quantize_q6_k(x: np.ndarray) -> bytes:
    x = np.ascontiguousarray(x, dtype=F32).reshape(-1, 256)
    nb = x.shape[0]
    scales, _L = make_qx_quants(x.reshape(nb * 16, 16), 32, 1)
    scales = scales.reshape(nb, 16)
    ax = np.abs(scales)
    idx = np.argmax(ax, axis=1)
    rows = np.arange(nb)
    max_abs = ax[rows, idx]
    max_scale = scales[rows, idx]
    out = np.zeros((nb, 210), dtype=np.uint8)
    active = max_abs >= GROUP_MAX_EPS
    if not np.any(active):
        return out.tobytes()
    iscale = np.zeros(nb, dtype=F32)
    iscale[active] = F32(-128) / max_scale[active]
    d = np.zeros(nb, dtype=F32)
    d[active] = F32(1) / iscale[active]
    d16 = _f16_store(d)
    sc = np.zeros((nb, 16), dtype=np.int32)
    for ib in range(16):
        sc[:, ib] = np.minimum(127, nearest_int(iscale * scales[:, ib]))
    d_f = d16.astype(F32)
    L = np.zeros((nb, 256), dtype=np.int32)
    for j in range(16):
        dd = d_f * sc[:, j].astype(F32)
        use = dd != 0
        if not np.any(use):
            continue
        q = nearest_int(x[use, 16 * j : 16 * j + 16] / dd[use, None])
        L[use, 16 * j : 16 * j + 16] = np.clip(q, -32, 31) + 32
    ql = np.zeros((nb, 128), dtype=np.uint8)
    qh = np.zeros((nb, 64), dtype=np.uint8)
    for half in range(2):
        base = half * 128
        for l in range(32):
            q1 = L[:, base + l] & 0xF
            q2 = L[:, base + l + 32] & 0xF
            q3 = L[:, base + l + 64] & 0xF
            q4 = L[:, base + l + 96] & 0xF
            ql[:, half * 64 + l] = (q1 | (q3 << 4)).astype(np.uint8)
            ql[:, half * 64 + 32 + l] = (q2 | (q4 << 4)).astype(np.uint8)
            qh[:, half * 32 + l] = (
                (L[:, base + l] >> 4)
                | ((L[:, base + l + 32] >> 4) << 2)
                | ((L[:, base + l + 64] >> 4) << 4)
                | ((L[:, base + l + 96] >> 4) << 6)
            ).astype(np.uint8)
    out[:, 0:128] = ql
    out[:, 128:192] = qh
    out[:, 192:208] = sc.astype(np.int8).view(np.uint8)
    out[:, 208:210] = d16.view(np.uint8).reshape(nb, 2)
    # inactive blocks stay zero, matching memset of the ref
    out[~active] = 0
    return out.tobytes()


def _best_index_iq4(x: np.ndarray) -> np.ndarray:
    # l = 15 - count(x < mid[k] for k in 0..14)
    return (15 - np.sum(x[..., None] < _IQ4_MID, axis=-1)).astype(np.int32)


def quantize_iq4_xs(x: np.ndarray) -> bytes:
    x = np.ascontiguousarray(x, dtype=F32).reshape(-1, 256)
    nb = x.shape[0]
    sub = x.reshape(nb * 8, 32)
    weight = sub * sub
    ax = np.abs(sub)
    idx = np.argmax(ax, axis=1)
    rows = np.arange(sub.shape[0])
    amax = ax[rows, idx]
    maxv = sub[rows, idx]
    scales = np.zeros(sub.shape[0], dtype=F32)
    active = amax >= GROUP_MAX_EPS
    ntry = 7
    nt = 2 * ntry + 2
    if np.any(active):
        d0 = -maxv / KVALUES_IQ4NL[0]
        idt = np.zeros((sub.shape[0], nt), dtype=F32)
        idt[:, 0] = 0
        np.divide(F32(1), d0, out=idt[:, 0], where=active)
        for t in range(1, nt):
            idt[active, t] = (F32(t - 1 - ntry) + KVALUES_IQ4NL[0]) / maxv[active]
        sqx = np.zeros((sub.shape[0], nt), dtype=F32)
        sq2 = np.zeros((sub.shape[0], nt), dtype=F32)
        # sum in j order to match C float32 accumulation
        for j in range(32):
            w = weight[:, j]
            xv = sub[:, j]
            for t in range(nt):
                q = KVALUES_IQ4NL[_best_index_iq4(idt[:, t] * xv)]
                sqx[:, t] += w * q * xv
                sq2[:, t] += w * q * q
        d = np.zeros(sub.shape[0], dtype=F32)
        np.divide(sqx[:, 0], sq2[:, 0], out=d, where=sq2[:, 0] > 0)
        best = d * sqx[:, 0]
        for t in range(1, nt):
            better = (sq2[:, t] > 0) & (sqx[:, t] * sqx[:, t] > best * sq2[:, t])
            dt = np.zeros(sub.shape[0], dtype=F32)
            np.divide(sqx[:, t], sq2[:, t], out=dt, where=sq2[:, t] > 0)
            d[better] = dt[better]
            best[better] = d[better] * sqx[better, t]
        scales[active] = d[active]
    scales = scales.reshape(nb, 8)
    ax_s = np.abs(scales)
    idx_s = np.argmax(ax_s, axis=1)
    rows_b = np.arange(nb)
    max_scale = scales[rows_b, idx_s]
    # if all scales zero, max_scale stays 0
    d_super = -max_scale / F32(32)
    d16 = _f16_store(d_super)
    id_ = np.zeros(nb, dtype=F32)
    np.divide(F32(1), d_super, out=id_, where=d_super != 0)
    L = np.zeros((nb, 256), dtype=np.int32)
    scales_h = np.zeros(nb, dtype=np.uint16)
    scales_l = np.zeros((nb, 4), dtype=np.uint8)
    for ib in range(8):
        l = nearest_int(id_ * scales[:, ib])
        l = np.clip(l, -32, 31)
        dl = d_super * l.astype(F32)
        idl = np.zeros(nb, dtype=F32)
        np.divide(F32(1), dl, out=idl, where=dl != 0)
        L[:, ib * 32 : ib * 32 + 32] = _best_index_iq4(idl[:, None] * x[:, ib * 32 : ib * 32 + 32])
        lp = l + 32
        l_l = (lp & 0xF).astype(np.uint8)
        l_h = (lp >> 4).astype(np.uint16)
        if ib % 2 == 0:
            scales_l[:, ib // 2] = l_l
        else:
            scales_l[:, ib // 2] |= l_l << 4
        scales_h |= l_h << (2 * (ib % 8))
    qs = np.zeros((nb, 128), dtype=np.uint8)
    for i in range(8):
        qs[:, i * 16 : (i + 1) * 16] = (
            L[:, 32 * i : 32 * i + 16] | (L[:, 32 * i + 16 : 32 * i + 32] << 4)
        ).astype(np.uint8)
    out = np.empty((nb, 136), dtype=np.uint8)
    out[:, 0:2] = d16.view(np.uint8).reshape(nb, 2)
    out[:, 2:4] = scales_h.view(np.uint8).reshape(nb, 2)
    out[:, 4:8] = scales_l
    out[:, 8:136] = qs
    return out.tobytes()


QUANTIZE = {
    "Q8_0": quantize_q8_0,
    "Q3_K": quantize_q3_k,
    "Q4_K": quantize_q4_k,
    "Q5_K": quantize_q5_k,
    "Q6_K": quantize_q6_k,
    "IQ4_XS": quantize_iq4_xs,
}



def gguf_matrix(flat: np.ndarray, hf_shape: tuple[int, ...]) -> np.ndarray:
    """GGUF stores 2-D weights with the HF shape reversed; layout matches C-order HF."""
    n = int(np.prod(hf_shape))
    if flat.size != n:
        raise ValueError(f"GGUF tensor has {flat.size} elements, expected {n}")
    return flat.reshape(hf_shape)


def _v_perm(n: int, num_k: int, num_v_per_k: int, head_dim: int, reverse: bool) -> np.ndarray:
    idx = np.arange(n).reshape(num_k, num_v_per_k, head_dim)
    if reverse:
        # Inverse of grouped (K, V/K, D) -> tiled (V/K, K, D).
        idx = np.arange(n).reshape(num_v_per_k, num_k, head_dim).transpose(1, 0, 2)
    else:
        idx = idx.transpose(1, 0, 2)
    return np.ascontiguousarray(idx).reshape(n)


def linear_attn_params(kv: dict[str, Any], config: dict[str, Any] | None) -> dict[str, int] | None:
    arch = kv.get("general.architecture")
    num_k = kv.get(f"{arch}.ssm.group_count") if arch else None
    num_v = kv.get(f"{arch}.ssm.time_step_rank") if arch else None
    head_dim = kv.get(f"{arch}.ssm.state_size") if arch else None
    text = (config or {}).get("text_config", config or {})
    if num_k is None:
        num_k = text.get("linear_num_key_heads")
    if num_v is None:
        num_v = text.get("linear_num_value_heads")
    if head_dim is None:
        head_dim = text.get("linear_key_head_dim") or text.get("linear_value_head_dim")
    if not (num_k and num_v and head_dim):
        return None
    num_k, num_v, head_dim = int(num_k), int(num_v), int(head_dim)
    if num_k == num_v:
        return {"num_k": num_k, "num_v": num_v, "head_dim": head_dim, "num_v_per_k": 1}
    if num_v % num_k != 0:
        return None
    return {
        "num_k": num_k,
        "num_v": num_v,
        "head_dim": head_dim,
        "num_v_per_k": num_v // num_k,
    }


def undo_qwen_v_reorder(
    W: np.ndarray, suffix: str, params: dict[str, int] | None
) -> np.ndarray:
    """Map a llama.cpp Qwen linear-attn matrix back to HuggingFace row/column order."""
    if not params or params["num_k"] == params["num_v"]:
        return W
    nk, nvpk, hd = params["num_k"], params["num_v_per_k"], params["head_dim"]
    if suffix.endswith("linear_attn.in_proj_qkv"):
        q_dim = nk * hd
        k_dim = nk * hd
        v = W[q_dim + k_dim :]
        perm = _v_perm(v.shape[0], nk, nvpk, hd, reverse=True)
        out = W.copy()
        out[q_dim + k_dim :] = v[perm]
        return out
    if suffix.endswith("linear_attn.in_proj_z"):
        perm = _v_perm(W.shape[0], nk, nvpk, hd, reverse=True)
        return W[perm]
    if suffix.endswith("linear_attn.out_proj"):
        perm = _v_perm(W.shape[1], nk, nvpk, hd, reverse=True)
        return W[:, perm]
    return W


def apply_qwen_v_reorder(
    W: np.ndarray, suffix: str, params: dict[str, int] | None
) -> np.ndarray:
    """Map a HuggingFace Qwen linear-attn matrix into llama.cpp row/column order."""
    if not params or params["num_k"] == params["num_v"]:
        return W
    nk, nvpk, hd = params["num_k"], params["num_v_per_k"], params["head_dim"]
    if suffix.endswith("linear_attn.in_proj_qkv"):
        q_dim = nk * hd
        k_dim = nk * hd
        v = W[q_dim + k_dim :]
        perm = _v_perm(v.shape[0], nk, nvpk, hd, reverse=False)
        out = W.copy()
        out[q_dim + k_dim :] = v[perm]
        return out
    if suffix.endswith("linear_attn.in_proj_z"):
        perm = _v_perm(W.shape[0], nk, nvpk, hd, reverse=False)
        return W[perm]
    if suffix.endswith("linear_attn.out_proj"):
        perm = _v_perm(W.shape[1], nk, nvpk, hd, reverse=False)
        return W[:, perm]
    return W


def gguf_candidates(prefix: str) -> list[str]:
    layer, suffix = layer_and_suffix(prefix)
    names: list[str] = []
    if layer is not None and suffix in GGUF_STEM:
        names.append(f"blk.{layer}.{GGUF_STEM[suffix]}.weight")
    if layer is not None:
        names.append(f"blk.{layer}.{suffix}.weight")
    p = strip_peft_prefix(prefix)
    names.append(p + ".weight")
    names.append(p)
    seen = set()
    out = []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


class GgufFile:
    def __init__(self, spec: str, revision: str = "main"):
        self.spec = spec
        resolved = resolve_gguf_spec(spec, revision)
        self.source, self.label = open_spec(resolved, revision)
        self.header = parse_gguf(self.source)

    def tensor_bytes(self, name: str) -> tuple[str, bytes, int]:
        info = self.header["tensors"][name]
        n = int(np.prod(info["dims"]))
        type_name = info["type"]
        nbytes = ggml_nbytes(type_name, n)
        start = self.header["data_offset"] + int(info["offset"])
        raw = self.source.read(start, start + nbytes - 1)
        return type_name, raw, n

    def dequant(self, name: str) -> tuple[str, np.ndarray]:
        type_name, raw, n = self.tensor_bytes(name)
        if type_name not in DEQUANT:
            raise ValueError(f"unsupported GGUF type {type_name} for {name}")
        return type_name, DEQUANT[type_name](raw, n)


def load_gguf_weight(
    gguf: GgufFile,
    prefix: str,
    hf_shape: tuple[int, ...],
    sibling_shapes: dict[str, tuple[int, ...]],
    la_params: dict[str, int] | None,
) -> tuple[str, str, np.ndarray]:
    """Return (gguf_name, type, matrix in HF layout)."""
    tensors = gguf.header["tensors"]
    layer, suffix = layer_and_suffix(prefix)
    for name in gguf_candidates(prefix):
        if name in tensors:
            type_name, flat = gguf.dequant(name)
            W = gguf_matrix(flat, hf_shape)
            W = undo_qwen_v_reorder(W, suffix, la_params)
            return name, type_name, W

    # Fused Qwen linear-attn: attn_qkv + attn_gate -> attn_qkv_gate.
    if layer is not None and suffix in (
        "linear_attn.in_proj_qkv",
        "linear_attn.in_proj_z",
    ):
        fused = f"blk.{layer}.attn_qkv_gate.weight"
        if fused in tensors:
            qkv_shape = sibling_shapes.get("qkv")
            z_shape = sibling_shapes.get("z")
            if qkv_shape is None or z_shape is None:
                raise KeyError(f"fused {fused} needs both in_proj_qkv and in_proj_z shapes")
            fused_shape = (qkv_shape[0] + z_shape[0], hf_shape[1])
            type_name, flat = gguf.dequant(fused)
            fused_W = gguf_matrix(flat, fused_shape)
            qkv = undo_qwen_v_reorder(fused_W[: qkv_shape[0]], "linear_attn.in_proj_qkv", la_params)
            z = undo_qwen_v_reorder(fused_W[qkv_shape[0] :], "linear_attn.in_proj_z", la_params)
            W = qkv if suffix.endswith("in_proj_qkv") else z
            return fused, type_name, W

    if layer is not None and suffix in ("linear_attn.in_proj_a", "linear_attn.in_proj_b"):
        fused = f"blk.{layer}.ssm_beta_alpha.weight"
        if fused in tensors:
            a_shape = sibling_shapes.get("a")
            b_shape = sibling_shapes.get("b")
            if a_shape is None or b_shape is None:
                raise KeyError(f"fused {fused} needs both in_proj_a and in_proj_b shapes")
            # Converter cats beta then alpha: SSM_BETA, SSM_ALPHA.
            fused_shape = (b_shape[0] + a_shape[0], hf_shape[1])
            type_name, flat = gguf.dequant(fused)
            fused_W = gguf_matrix(flat, fused_shape)
            beta = undo_qwen_v_reorder(fused_W[: b_shape[0]], "linear_attn.in_proj_b", la_params)
            alpha = undo_qwen_v_reorder(fused_W[b_shape[0] :], "linear_attn.in_proj_a", la_params)
            W = alpha if suffix.endswith("in_proj_a") else beta
            return fused, type_name, W

    raise KeyError(f"no GGUF tensor for {prefix}")


CAST_TYPES = {"F32", "F16", "BF16"}


def quant_dequant(W: np.ndarray, type_name: str) -> np.ndarray:
    """Return Q(W): W cast, or GGML-quantized and dequantized, in the same layout."""
    W = np.asarray(W, dtype=np.float32)
    if type_name == "F32":
        return W.copy()
    if type_name == "F16":
        return fp32_to_f16_rne(W)
    if type_name == "BF16":
        return fp32_to_bf16_rne(W)
    if type_name not in QUANTIZE:
        raise ValueError(
            f"no GGML quantizer for {type_name}; pass --base-gguf with a matching quantized base"
        )
    flat = np.ascontiguousarray(W).reshape(-1)
    bs = GGML_BLOCK[type_name][0]
    if flat.size % bs != 0:
        raise ValueError(f"{type_name} needs a multiple of {bs} elements, got {flat.size}")
    raw = QUANTIZE[type_name](flat)
    return DEQUANT[type_name](raw, flat.size).reshape(W.shape)


def _with_suffix(prefix: str, suffix: str, new_suffix: str) -> str:
    if not prefix.endswith(suffix):
        raise KeyError(f"{prefix} does not end with {suffix}")
    return prefix[: -len(suffix)] + new_suffix


def _base_weight(prefix: str, base: TensorStore) -> np.ndarray:
    return base.get(resolve_base_name(prefix, base.weight_map))


def matched_base_quant(
    prefix: str,
    W: np.ndarray,
    gname: str,
    gtype: str,
    base: TensorStore,
    sibling_shapes: dict[str, tuple[int, ...]],
    la_params: dict[str, int] | None,
    base_gguf: GgufFile | None,
) -> tuple[np.ndarray, str]:
    """Return (Q(W) in HF layout, source tag)."""
    if base_gguf is not None:
        _name, _typ, QW = load_gguf_weight(
            base_gguf, prefix, tuple(W.shape), sibling_shapes, la_params
        )
        if QW.shape != W.shape:
            raise ValueError(f"base GGUF {prefix} shape {QW.shape} != base {W.shape}")
        return QW, "base-gguf"

    layer, suffix = layer_and_suffix(prefix)
    if gname.endswith("attn_qkv_gate.weight"):
        qkv_prefix = _with_suffix(prefix, suffix, "linear_attn.in_proj_qkv")
        z_prefix = _with_suffix(prefix, suffix, "linear_attn.in_proj_z")
        qkv = apply_qwen_v_reorder(_base_weight(qkv_prefix, base), "linear_attn.in_proj_qkv", la_params)
        z = apply_qwen_v_reorder(_base_weight(z_prefix, base), "linear_attn.in_proj_z", la_params)
        fused = np.concatenate([qkv, z], axis=0)
        Qf = quant_dequant(fused, gtype)
        qkv_n = qkv.shape[0]
        qkv_q = undo_qwen_v_reorder(Qf[:qkv_n], "linear_attn.in_proj_qkv", la_params)
        z_q = undo_qwen_v_reorder(Qf[qkv_n:], "linear_attn.in_proj_z", la_params)
        QW = qkv_q if suffix.endswith("in_proj_qkv") else z_q
        return QW, "quantize"
    if gname.endswith("ssm_beta_alpha.weight"):
        a_prefix = _with_suffix(prefix, suffix, "linear_attn.in_proj_a")
        b_prefix = _with_suffix(prefix, suffix, "linear_attn.in_proj_b")
        beta = _base_weight(b_prefix, base)
        alpha = _base_weight(a_prefix, base)
        fused = np.concatenate([beta, alpha], axis=0)
        Qf = quant_dequant(fused, gtype)
        beta_q = Qf[: beta.shape[0]]
        alpha_q = Qf[beta.shape[0] :]
        QW = alpha_q if suffix.endswith("in_proj_a") else beta_q
        return QW, "quantize"

    layout = apply_qwen_v_reorder(W, suffix, la_params)
    Q_layout = quant_dequant(layout, gtype)
    QW = undo_qwen_v_reorder(Q_layout, suffix, la_params)
    source = "cast" if gtype in CAST_TYPES else "quantize"
    return QW, source


# ---------------------------------------------------------------------------
# Audit driver
# ---------------------------------------------------------------------------

def log(msg: str, quiet: bool = False) -> None:
    if not quiet:
        print(msg, file=sys.stderr, flush=True)


def load_base_config(base_spec: str, revision: str) -> dict[str, Any] | None:
    path = Path(base_spec).expanduser()
    try:
        if path.is_dir() and (path / "config.json").is_file():
            return json.loads((path / "config.json").read_text())
        if looks_like_hf_repo(base_spec) or (base_spec.count("/") == 1 and not path.exists()):
            repo = "/".join(base_spec.split("/")[:2])
            src = HttpSource(hf_resolve(repo, "config.json", revision))
            size = src.size() or 1_000_000
            return json.loads(src.read(0, size - 1).decode("utf-8"))
    except Exception:
        return None
    return None


def evaluate_pair(
    prefix: str,
    key_a: str,
    key_b: str,
    adapter: TensorStore,
    base: TensorStore,
    scale: float,
    rng: np.random.Generator,
    gguf: GgufFile | None,
    sibling_shapes: dict[int, dict[str, tuple[int, ...]]],
    la_params: dict[str, int] | None,
    base_gguf: GgufFile | None = None,
) -> dict[str, Any]:
    A = adapter.get(key_a)
    B = adapter.get(key_b)
    dW = reconstruct_delta(A, B, scale)
    base_name = resolve_base_name(prefix, base.weight_map)
    W = base.get(base_name)
    if W.shape != dW.shape:
        raise ValueError(f"{prefix}: base {W.shape} vs dW {dW.shape}")
    layer, suffix = layer_and_suffix(prefix)
    row: dict[str, Any] = {
        "name": prefix,
        "base_name": base_name,
        "layer": layer,
        "suffix": suffix,
        "shape": list(W.shape),
    }
    row.update(merge_metrics(W, dW, rng))
    if gguf is not None:
        sib = sibling_shapes.get(layer, {}) if layer is not None else {}
        try:
            gname, gtype, Wg = load_gguf_weight(gguf, prefix, tuple(W.shape), sib, la_params)
            if Wg.shape != W.shape:
                raise ValueError(f"GGUF {gname} shape {Wg.shape} != base {W.shape}")
            metrics = survival_metrics(Wg - W, dW)
            row["gguf_name"] = gname
            row["gguf_type"] = gtype
            for k, v in metrics.items():
                row[f"{k}_gguf"] = v
            try:
                QW, q_source = matched_base_quant(
                    prefix, W, gname, gtype, base, sib, la_params, base_gguf
                )
                if QW.shape != W.shape:
                    raise ValueError(f"Q(W) shape {QW.shape} != base {W.shape}")
                matched = survival_metrics(Wg - QW, dW)
                base_only = survival_metrics(QW - W, dW)
                row["gguf_q_source"] = q_source
                for k, v in matched.items():
                    row[f"{k}_gguf_matched"] = v
                row["proj_gguf_base_only"] = base_only["proj"]
            except Exception as exc:
                row["gguf_matched_error"] = str(exc)
        except Exception as exc:
            row["gguf_error"] = str(exc)
    return row


def aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    keys_by_mode = {
        "bf16_rne": ["zero_frac_bf16", "theory_zero_frac", "proj_bf16", "cos_bf16", "l1_ratio_bf16", "l2_ratio_bf16"],
        "f16_rne": ["zero_frac_f16", "proj_f16", "cos_f16", "l1_ratio_f16", "l2_ratio_f16"],
        "bf16_sr": ["zero_frac_sr", "proj_sr", "cos_sr", "l1_ratio_sr", "l2_ratio_sr"],
    }
    summary: dict[str, Any] = {}
    for mode, keys in keys_by_mode.items():
        summary[mode] = {k: summarize([r[k] for r in rows]) for k in keys}
    summary["max_abs_W"] = summarize([r["max_abs_W"] for r in rows])
    summary["f16_safe"] = all(r["f16_safe"] for r in rows)
    summary["n_f16_unsafe"] = sum(1 for r in rows if not r["f16_safe"])
    by_suf: dict[str, Any] = {}
    for suf in sorted({r["suffix"] for r in rows}):
        sub = [r for r in rows if r["suffix"] == suf]
        by_suf[suf] = {
            "n": len(sub),
            "zero_frac_bf16": summarize([r["zero_frac_bf16"] for r in sub]),
            "proj_bf16": summarize([r["proj_bf16"] for r in sub]),
            "proj_f16": summarize([r["proj_f16"] for r in sub]),
            "proj_sr": summarize([r["proj_sr"] for r in sub]),
        }
    summary["by_suffix"] = by_suf
    gguf_rows = [r for r in rows if "proj_gguf" in r]
    if gguf_rows:
        summary["gguf"] = {
            "n": len(gguf_rows),
            "proj": summarize([r["proj_gguf"] for r in gguf_rows]),
            "cos": summarize([r["cos_gguf"] for r in gguf_rows]),
            "zero_frac": summarize([r["zero_frac_gguf"] for r in gguf_rows]),
            "types": sorted({r.get("gguf_type", "?") for r in gguf_rows}),
        }
        skipped = [r["name"] for r in rows if "gguf_error" in r]
        if skipped:
            summary["gguf"]["errors"] = skipped
        matched_rows = [r for r in gguf_rows if "proj_gguf_matched" in r]
        if matched_rows:
            summary["gguf"]["matched"] = {
                "n": len(matched_rows),
                "proj": summarize([r["proj_gguf_matched"] for r in matched_rows]),
                "cos": summarize([r["cos_gguf_matched"] for r in matched_rows]),
                "zero_frac": summarize([r["zero_frac_gguf_matched"] for r in matched_rows]),
                "base_only_proj": summarize([r["proj_gguf_base_only"] for r in matched_rows]),
                "sources": sorted({r.get("gguf_q_source", "?") for r in matched_rows}),
            }
        matched_skipped = [r["name"] for r in rows if "gguf_matched_error" in r]
        if matched_skipped:
            summary["gguf"]["matched_errors"] = matched_skipped
    return summary


def _fmt_stat(s: dict[str, float], pct: bool = False) -> str:
    if pct:
        return (
            f"median {100 * s['median']:5.1f}%  mean {100 * s['mean']:5.1f}%  "
            f"min {100 * s['min']:5.1f}%  max {100 * s['max']:5.1f}%"
        )
    return (
        f"median {s['median']:.4f}  mean {s['mean']:.4f}  "
        f"min {s['min']:.4f}  max {s['max']:.4f}"
    )


def print_report(result: dict[str, Any]) -> None:
    print(f"lora-merge-audit {__version__}")
    print(f"base:     {result['base']}")
    print(f"adapter:  {result['adapter']}")
    if result.get("gguf"):
        print(f"gguf:     {result['gguf']}")
    if result.get("base_gguf"):
        print(f"base_gguf:{result['base_gguf']}")
    print(
        f"matrices: {result['n_evaluated']} evaluated / {result['n_pairs']} LoRA pairs"
        f"  scale={result['scale']}"
    )
    print()
    s = result["summary"]
    print("BF16 merge, round-to-nearest-even")
    print(f"  zero_frac         {_fmt_stat(s['bf16_rne']['zero_frac_bf16'], pct=True)}")
    print(f"  theory_zero_frac  {_fmt_stat(s['bf16_rne']['theory_zero_frac'], pct=True)}")
    print(f"  proj              {_fmt_stat(s['bf16_rne']['proj_bf16'])}")
    print(f"  cos               {_fmt_stat(s['bf16_rne']['cos_bf16'])}")
    print(f"  l1_ratio          {_fmt_stat(s['bf16_rne']['l1_ratio_bf16'])}")
    print(f"  l2_ratio          {_fmt_stat(s['bf16_rne']['l2_ratio_bf16'])}")
    print()
    print("F16 merge, round-to-nearest-even")
    print(f"  zero_frac         {_fmt_stat(s['f16_rne']['zero_frac_f16'], pct=True)}")
    print(f"  proj              {_fmt_stat(s['f16_rne']['proj_f16'])}")
    print(f"  cos               {_fmt_stat(s['f16_rne']['cos_f16'])}")
    mx = s["max_abs_W"]["max"]
    if s["f16_safe"]:
        print(f"  F16 range         max |W| = {mx:.4g}  (ceiling {F16_MAX:g}: safe)")
    else:
        print(
            f"  F16 range         max |W| = {mx:.4g}  "
            f"(ceiling {F16_MAX:g}: {s['n_f16_unsafe']} matrices overflow)"
        )
    print()
    print("BF16 merge, stochastic rounding")
    print(f"  zero_frac         {_fmt_stat(s['bf16_sr']['zero_frac_sr'], pct=True)}")
    print(f"  proj              {_fmt_stat(s['bf16_sr']['proj_sr'])}")
    print(f"  cos               {_fmt_stat(s['bf16_sr']['cos_sr'])}")
    print()
    print("By target type (medians)")
    print(
        f"  {'suffix':32s} {'n':>3s}  {'zero%':>6s}  {'bf16':>6s}  {'f16':>6s}  {'sr':>6s}"
    )
    for suf, row in s["by_suffix"].items():
        print(
            f"  {suf:32s} {row['n']:3d}  "
            f"{100 * row['zero_frac_bf16']['median']:5.1f}%  "
            f"{row['proj_bf16']['median']:6.3f}  "
            f"{row['proj_f16']['median']:6.3f}  "
            f"{row['proj_sr']['median']:6.3f}"
        )
    if "gguf" in s:
        g = s["gguf"]
        print()
        print(f"GGUF raw      <W_shipped - W, dW> / ||dW||^2   types={','.join(g['types'])}")
        print(f"  proj              {_fmt_stat(g['proj'])}")
        print(f"  cos               {_fmt_stat(g['cos'])}")
        print(f"  zero_frac         {_fmt_stat(g['zero_frac'], pct=True)}")
        if g.get("matched"):
            m = g["matched"]
            print(
                "GGUF matched  <W_shipped - Q(W), dW> / ||dW||^2"
                f"   sources={','.join(m['sources'])}"
            )
            print(f"  proj              {_fmt_stat(m['proj'])}")
            print(f"  cos               {_fmt_stat(m['cos'])}")
            print(f"  zero_frac         {_fmt_stat(m['zero_frac'], pct=True)}")
            print(f"  base_only proj    {_fmt_stat(m['base_only_proj'])}")
        if g.get("errors"):
            print(f"  skipped           {len(g['errors'])} matrices")
            for name in g["errors"][:8]:
                err = next(r["gguf_error"] for r in result["matrices"] if r["name"] == name)
                print(f"    {name}: {err}")
        if g.get("matched_errors"):
            print(f"  matched skipped   {len(g['matched_errors'])} matrices")
            for name in g["matched_errors"][:8]:
                err = next(
                    r["gguf_matched_error"] for r in result["matrices"] if r["name"] == name
                )
                print(f"    {name}: {err}")
    bf = s["bf16_rne"]["proj_bf16"]["median"]
    f16 = s["f16_rne"]["proj_f16"]["median"]
    zf = s["bf16_rne"]["zero_frac_bf16"]["median"]
    print()
    if bf < 0.9 and f16 >= 0.95:
        print(
            f"BF16 RNE keeps a median projection of {bf:.3f} "
            f"({100 * zf:.1f}% of entries unchanged). F16 keeps {f16:.3f}."
        )
    elif bf >= 0.95:
        print(f"BF16 RNE keeps a median projection of {bf:.3f}.")
    else:
        print(
            f"BF16 RNE median projection {bf:.3f}; F16 median projection {f16:.3f}."
        )


def run_audit(args: argparse.Namespace) -> dict[str, Any]:
    quiet = bool(args.json)
    adapter_spec = resolve_adapter_spec(args.adapter, args.revision)
    log(f"adapter: {adapter_spec}", quiet)
    adapter = TensorStore(adapter_spec, args.revision)
    pairs = find_lora_pairs(adapter.names())
    if not pairs:
        raise SystemExit("no LoRA A/B pairs found in the adapter")
    rank = int(adapter.get(pairs[0][1]).shape[0])
    adapter_path = Path(adapter_spec)
    adapter_dir = adapter_path.parent if adapter_path.is_file() else None
    scale = args.scale if args.scale is not None else lora_scale(adapter.metadata(), adapter_dir, rank)
    log(f"LoRA pairs: {len(pairs)}  rank={rank}  scale={scale}", quiet)

    layers = None
    if args.layers:
        layers = [int(x) for x in args.layers.split(",") if x.strip() != ""]
    n = len(pairs) if args.all else args.sample
    chosen = stratified_sample(pairs, n, args.seed, layers)
    log(f"evaluating {len(chosen)} matrices", quiet)

    log(f"base: {args.base}", quiet)
    base = TensorStore(args.base, args.revision)
    base_names = [resolve_base_name(p[0], base.weight_map) for p in chosen]
    if args.gguf and not args.base_gguf:
        # Fused Q(W) needs the sibling half of the base weight.
        sibling_suffix = {
            "linear_attn.in_proj_qkv": "linear_attn.in_proj_z",
            "linear_attn.in_proj_z": "linear_attn.in_proj_qkv",
            "linear_attn.in_proj_a": "linear_attn.in_proj_b",
            "linear_attn.in_proj_b": "linear_attn.in_proj_a",
        }
        for prefix, _ka, _kb in chosen:
            _layer, suffix = layer_and_suffix(prefix)
            other = sibling_suffix.get(suffix)
            if other is None:
                continue
            try:
                base_names.append(resolve_base_name(_with_suffix(prefix, suffix, other), base.weight_map))
            except KeyError:
                pass
    log("fetching safetensors headers", quiet)
    base.prefetch_headers(base_names, workers=args.workers)
    adapter.prefetch_headers([k for p in chosen for k in (p[1], p[2])], workers=args.workers)

    if args.base_gguf and not args.gguf:
        raise SystemExit("--base-gguf requires --gguf")

    gguf = None
    base_gguf = None
    la_params = None
    sibling_shapes: dict[int, dict[str, tuple[int, ...]]] = {}
    if args.gguf:
        log(f"gguf: {args.gguf}", quiet)
        gguf = GgufFile(args.gguf, args.gguf_revision or args.revision)
        config = load_base_config(args.base, args.revision)
        la_params = linear_attn_params(gguf.header["kv"], config)
        if args.base_gguf:
            log(f"base_gguf: {args.base_gguf}", quiet)
            base_gguf = GgufFile(args.base_gguf, args.base_gguf_revision or args.gguf_revision or args.revision)
            if la_params is None:
                la_params = linear_attn_params(base_gguf.header["kv"], config)
        # Shapes for fused tensors: read LoRA B rows (cheap) rather than base W.
        for prefix, _ka, kb in pairs:
            layer, suffix = layer_and_suffix(prefix)
            if layer is None:
                continue
            info = adapter.info(kb)
            out_dim = int(info["shape"][0])
            # Base in-dim is not needed for the split; use 0 as placeholder cols.
            slot = sibling_shapes.setdefault(layer, {})
            if suffix.endswith("in_proj_qkv"):
                slot["qkv"] = (out_dim, 0)
            elif suffix.endswith("in_proj_z"):
                slot["z"] = (out_dim, 0)
            elif suffix.endswith("in_proj_a"):
                slot["a"] = (out_dim, 0)
            elif suffix.endswith("in_proj_b"):
                slot["b"] = (out_dim, 0)

    rng_master = np.random.default_rng(args.seed)
    # Independent streams per matrix so thread scheduling cannot change SR.
    seeds = rng_master.integers(0, 2**63 - 1, size=len(chosen), dtype=np.int64)

    rows: list[dict[str, Any] | None] = [None] * len(chosen)

    def job(i: int) -> tuple[int, dict[str, Any]]:
        prefix, ka, kb = chosen[i]
        rng = np.random.default_rng(int(seeds[i]))
        return i, evaluate_pair(
            prefix, ka, kb, adapter, base, scale, rng, gguf, sibling_shapes, la_params, base_gguf
        )

    t0 = time.time()
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(job, i) for i in range(len(chosen))]
        for fut in as_completed(futs):
            i, row = fut.result()
            rows[i] = row
            done += 1
            extra = ""
            if "proj_gguf" in row:
                extra = f"  proj_gguf={row['proj_gguf']:.3f}"
                if "proj_gguf_matched" in row:
                    extra += f"  matched={row['proj_gguf_matched']:.3f}"
            log(f"  {done}/{len(chosen)}  {row['name']}  proj_bf16={row['proj_bf16']:.3f}{extra}", quiet)
    elapsed = time.time() - t0
    matrices = [r for r in rows if r is not None]
    result = {
        "version": __version__,
        "base": args.base,
        "adapter": adapter_spec,
        "gguf": args.gguf,
        "base_gguf": args.base_gguf,
        "scale": scale,
        "rank": rank,
        "seed": args.seed,
        "n_pairs": len(pairs),
        "n_evaluated": len(matrices),
        "elapsed_sec": elapsed,
        "matrices": matrices,
        "summary": aggregate(matrices),
    }
    return result


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="lora-merge-audit",
        description=(
            "Measure whether merging a LoRA into BF16 weights drops the update "
            "via round-to-nearest-even underflow. Reads only safetensors headers "
            "and sampled tensor byte ranges."
        ),
    )
    p.add_argument("--base", required=True, help="Base model: HF repo, local dir, or .safetensors")
    p.add_argument(
        "--adapter",
        required=True,
        help="LoRA adapter: HF repo, local .safetensors, or directory",
    )
    p.add_argument(
        "--gguf",
        help="Optional merged GGUF: local path, URL, or HF repo[/file.gguf]",
    )
    p.add_argument(
        "--base-gguf",
        help="Optional quantized base GGUF used as Q(W) for matched subtraction",
    )
    p.add_argument("--revision", default="main", help="HuggingFace revision for --base/--adapter")
    p.add_argument("--gguf-revision", default=None, help="HuggingFace revision for --gguf")
    p.add_argument("--base-gguf-revision", default=None, help="HuggingFace revision for --base-gguf")
    p.add_argument(
        "--sample",
        type=int,
        default=DEFAULT_SAMPLE,
        help=f"Stratified sample size (default {DEFAULT_SAMPLE})",
    )
    p.add_argument("--all", action="store_true", help="Evaluate every LoRA pair")
    p.add_argument("--layers", help="Comma-separated layer indices to include")
    p.add_argument("--seed", type=int, default=0, help="RNG seed for sampling and stochastic rounding")
    p.add_argument("--scale", type=float, default=None, help="Override LoRA scale (alpha/rank)")
    p.add_argument("--workers", type=int, default=8, help="Parallel range reads")
    p.add_argument("--json", action="store_true", help="Write JSON to stdout")
    p.add_argument("--version", action="version", version=f"lora-merge-audit {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_audit(args)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print_report(result)
        print(f"elapsed {result['elapsed_sec']:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
