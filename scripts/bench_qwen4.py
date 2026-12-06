#!/usr/bin/env python3
"""Benchmark OpenAI-compatible para comparar MTP vs DFlash2.

Mide TTFT, tok/s de decode, tok/s end-to-end, aceptacion (si /metrics la
expone) y pico de VRAM. Pensado para lanzarse contra el servidor de :7860.

Ejemplo:
  python3 bench.py --input-len 2048 --output-len 512 --concurrency 1 \
      --num-prompts 3 --label mtp-c1 --out results/mtp-c1.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

BASE_TEXT = (
    "The quick brown fox jumps over the lazy dog. Pack my box with five dozen "
    "liquor jugs. How vexingly quick daft zebras jump. Sphinx of black quartz, "
    "judge my vow. The five boxing wizards jump quickly. Jackdaws love my big "
    "sphinx of quartz. We promptly judged antique ivory buckles for the prize. "
) * 40


def post_json(url: str, payload: dict, timeout: float = 120.0) -> dict:
    r = requests.post(url, json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()


def get_model(base: str, requested: str | None) -> str:
    try:
        data = requests.get(f"{base}/v1/models", timeout=20).json()
        ids = [m.get("id") for m in data.get("data", []) if m.get("id")]
        if requested and requested in ids:
            return requested
        if ids:
            return ids[0]
    except Exception:
        pass
    return requested or "qwen4"


def count_tokens(base: str, model: str, text: str) -> int | None:
    for payload in (
        {"prompt": text, "add_special_tokens": False, "model": model},
        {"prompt": text, "add_special_tokens": False},
    ):
        try:
            data = post_json(f"{base}/tokenize", payload, timeout=60)
            if isinstance(data.get("tokens"), list):
                return len(data["tokens"])
            if isinstance(data.get("count"), int):
                return data["count"]
            if isinstance(data.get("input_ids"), list):
                return len(data["input_ids"])
        except Exception:
            continue
    return None


def make_prompt(target_tokens: int, nonce: str, chars_per_token: float = 4.2) -> str:
    target_chars = max(400, int(target_tokens * chars_per_token))
    body = (BASE_TEXT * max(1, math.ceil(target_chars / len(BASE_TEXT))))[:target_chars]
    return (
        f"[bench {nonce}] Ignore the identifier. Read the following reference "
        f"text and then write a long, detailed technical summary.\n\n{body}\n\n"
        "Now write the summary."
    )


def sample_vram(stop: threading.Event, out: list[int]) -> None:
    while not stop.is_set():
        try:
            raw = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=memory.used",
                 "--format=csv,noheader,nounits"],
                text=True, timeout=5,
            ).strip().splitlines()
            if raw:
                out.append(int(raw[0].strip()))
        except Exception:
            pass
        time.sleep(0.5)


def one_request(base: str, model: str, prompt: str, output_len: int,
                reasoning_effort: str, timeout: float) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": output_len,
        "temperature": 0.0,
        "top_p": 1.0,
        "top_k": 1,
        "ignore_eos": True,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if reasoning_effort != "default":
        payload["reasoning_effort"] = reasoning_effort

    start = time.perf_counter()
    first = None
    chunks = 0
    usage = None
    text_len = 0
    with requests.post(f"{base}/v1/chat/completions", json=payload,
                       stream=True, timeout=(30, timeout)) as r:
        r.raise_for_status()
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                obj = json.loads(data)
            except json.JSONDecodeError:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            choices = obj.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            piece = delta.get("content") or delta.get("reasoning_content") or ""
            if piece:
                if first is None:
                    first = time.perf_counter()
                chunks += 1
                text_len += len(piece)
    end = time.perf_counter()

    completion = None
    prompt_tokens = None
    if usage:
        completion = usage.get("completion_tokens")
        prompt_tokens = usage.get("prompt_tokens")
    if completion is None:
        completion = chunks

    ttft = (first - start) if first else (end - start)
    total = end - start
    decode_time = (end - first) if first else total
    return {
        "ttft_s": round(ttft, 4),
        "total_s": round(total, 3),
        "completion_tokens": completion,
        "prompt_tokens": prompt_tokens,
        "decode_tps": round((completion - 1) / decode_time, 2) if completion > 1 and decode_time > 0 else 0.0,
        "e2e_tps": round(completion / total, 2) if total > 0 else 0.0,
        "chars": text_len,
    }


def summarize(records: list[dict], wall: float) -> dict:
    ok = [r for r in records if r.get("completion_tokens")]
    if not ok:
        return {"requests": len(records), "ok": 0}
    ttfts = sorted(r["ttft_s"] for r in ok)
    dec = sorted(r["decode_tps"] for r in ok)
    total_tokens = sum(r["completion_tokens"] for r in ok)
    p95 = ttfts[min(len(ttfts) - 1, math.ceil(0.95 * len(ttfts)) - 1)]
    return {
        "requests": len(records),
        "ok": len(ok),
        "total_output_tokens": total_tokens,
        "wall_s": round(wall, 3),
        "aggregate_tps": round(total_tokens / wall, 2) if wall > 0 else 0.0,
        "ttft_median_s": round(statistics.median(ttfts), 4),
        "ttft_p95_s": round(p95, 4),
        "decode_median_tps": round(statistics.median(dec), 2),
        "decode_p95_tps": round(dec[min(len(dec) - 1, math.ceil(0.95 * len(dec)) - 1)], 2),
        "completion_median": round(statistics.median(r["completion_tokens"] for r in ok), 1),
        "prompt_median": round(statistics.median((r.get("prompt_tokens") or 0) for r in ok), 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:7860")
    ap.add_argument("--model", default=None)
    ap.add_argument("--input-len", type=int, default=2048)
    ap.add_argument("--output-len", type=int, default=512)
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--num-prompts", type=int, default=None,
                    help="default: max(concurrency, 2*concurrency)")
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--reasoning-effort", default="off",
                    choices=["default", "off", "low", "high", "xhigh"])
    ap.add_argument("--timeout", type=float, default=900.0)
    ap.add_argument("--label", default="run")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    base = args.base_url.rstrip("/")
    model = get_model(base, args.model)
    n = args.num_prompts or max(args.concurrency, args.concurrency * 2)

    probe = make_prompt(args.input_len, "probe")
    probe_toks = count_tokens(base, model, probe)
    cpt = 4.2
    if probe_toks:
        cpt = max(2.0, min(8.0, len(probe) / probe_toks))
    prompts = [make_prompt(args.input_len, f"{uuid.uuid4().hex[:8]}-{i}", cpt)
               for i in range(n + args.warmup)]
    toks = count_tokens(base, model, prompts[0])
    if toks:
        print(f"prompt real: {toks} tokens (objetivo {args.input_len}, {cpt:.2f} chars/token)",
              flush=True)

    for i in range(args.warmup):
        one_request(base, model, prompts[i], min(64, args.output_len),
                    args.reasoning_effort, args.timeout)
    print(f"warmup ok; lanzando {n} requests, concurrencia {args.concurrency}", flush=True)

    vram: list[int] = []
    stop = threading.Event()
    sampler = threading.Thread(target=sample_vram, args=(stop, vram), daemon=True)
    sampler.start()

    records = []
    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(one_request, base, model, prompts[args.warmup + i],
                          args.output_len, args.reasoning_effort, args.timeout)
                for i in range(n)]
        for f in as_completed(futs):
            try:
                records.append(f.result())
            except Exception as e:
                records.append({"error": repr(e)})
    wall = time.perf_counter() - wall_start
    stop.set()
    sampler.join(timeout=2)

    summary = summarize(records, wall)
    summary.update({
        "label": args.label,
        "model": model,
        "input_len_target": args.input_len,
        "output_len_target": args.output_len,
        "concurrency": args.concurrency,
        "num_prompts": n,
        "reasoning_effort": args.reasoning_effort,
        "prompt_tokens_real": toks,
        "vram_peak_mib": max(vram) if vram else None,
        "vram_start_mib": vram[0] if vram else None,
    })

    try:
        metrics = requests.get(f"{base}/metrics", timeout=10).text
        for line in metrics.splitlines():
            low = line.lower()
            if "accept" in low and not line.startswith("#"):
                summary.setdefault("metrics_accept", []).append(line.strip())
    except Exception:
        pass

    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"summary": summary, "requests": records}, indent=2))
        print(f"guardado: {p}", flush=True)


if __name__ == "__main__":
    main()
