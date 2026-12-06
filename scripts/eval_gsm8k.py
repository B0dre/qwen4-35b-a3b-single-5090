#!/usr/bin/env python3
"""Eval rápida de GSM8K para comparar perfiles de KV cache.

Mismas preguntas, mismo prompt, greedy y reasoning_effort configurable.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

SYSTEM = (
    "You are a careful math problem solver. Solve the problem step by step. "
    "At the end, write one line exactly in the form '#### <number>' with the "
    "final numeric answer and nothing else on that line."
)


def normalize(s: str) -> str:
    return s.replace(",", "").replace("$", "").strip().rstrip(".")


def extract_answer(text: str) -> str | None:
    if not text:
        return None
    m = re.findall(r"####\s*\$?\s*(-?\d[\d,]*(?:\.\d+)?)", text)
    if m:
        return normalize(m[-1])
    nums = re.findall(r"-?\d[\d,]*(?:\.\d+)?", text)
    if nums:
        return normalize(nums[-1])
    return None


def ask(base: str, model: str, question: str, max_tokens: int,
        effort: str, timeout: float) -> dict:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ],
        "temperature": 0.0,
        "top_p": 1.0,
        "top_k": 1,
        "reasoning_effort": effort,
        "max_tokens": max_tokens,
    }
    start = time.perf_counter()
    r = requests.post(f"{base}/v1/chat/completions", json=payload, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    end = time.perf_counter()
    msg = data["choices"][0]["message"]
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    answer = extract_answer(content) or extract_answer(reasoning)
    usage = data.get("usage") or {}
    return {
        "answer": answer,
        "content": content,
        "reasoning_chars": len(reasoning),
        "completion_tokens": usage.get("completion_tokens"),
        "latency_s": round(end - start, 3),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:7860")
    ap.add_argument("--model", default="qwen4")
    ap.add_argument("--data", default="qwen4/data/gsm8k_test.jsonl")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--reasoning-effort", default="high")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--out", default="qwen4/results/quality/gsm8k.json")
    args = ap.parse_args()

    rows = [json.loads(line) for line in Path(args.data).read_text().splitlines() if line.strip()]
    rng = random.Random(args.seed)
    rng.shuffle(rows)
    rows = rows[:args.limit]

    base = args.base_url.rstrip("/")
    results = []
    t0 = time.perf_counter()

    def work(i_row):
        i, row = i_row
        gold = extract_answer(row["answer"]) or ""
        try:
            got = ask(base, args.model, row["question"], args.max_tokens,
                      args.reasoning_effort, 600)
        except Exception as e:
            got = {"answer": None, "content": "", "reasoning_chars": 0,
                   "completion_tokens": None, "latency_s": None, "error": repr(e)}
        ok = got.get("answer") is not None and gold and abs(
            float(got["answer"]) - float(gold)
        ) < 1e-6
        return {"i": i, "gold": gold, "correct": bool(ok), **got, "question": row["question"]}

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(work, (i, row)) for i, row in enumerate(rows)]
        for n, f in enumerate(as_completed(futs), 1):
            results.append(f.result())
            if n % 10 == 0:
                print(f"  {n}/{len(rows)}", flush=True)

    results.sort(key=lambda x: x["i"])
    correct = sum(1 for r in results if r["correct"])
    lat = [r["latency_s"] for r in results if r.get("latency_s")]
    toks = [r["completion_tokens"] for r in results if r.get("completion_tokens")]
    summary = {
        "n": len(results),
        "correct": correct,
        "accuracy": round(correct / len(results), 4) if results else 0.0,
        "limit": args.limit,
        "seed": args.seed,
        "reasoning_effort": args.reasoning_effort,
        "max_tokens": args.max_tokens,
        "concurrency": args.concurrency,
        "avg_latency_s": round(statistics.mean(lat), 3) if lat else None,
        "avg_completion_tokens": round(statistics.mean(toks), 1) if toks else None,
        "wall_s": round(time.perf_counter() - t0, 1),
        "parse_failures": sum(1 for r in results if r.get("answer") is None),
    }
    print(json.dumps(summary, indent=2))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "results": results}, indent=2))
    print("guardado:", out)


if __name__ == "__main__":
    main()
