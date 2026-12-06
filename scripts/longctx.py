#!/usr/bin/env python3
"""Long-context needle test for the Qwen4-35B-A3B server."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import requests

WORDS = (
    "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima "
    "mike november oscar papa quebec romeo sierra tango uniform victor whiskey "
    "xray yankee zulu system network process memory buffer stream signal vector "
    "matrix kernel thread socket packet protocol quantum engine model context "
    "token expert layer tensor window garden river mountain forest ocean desert "
    "island valley cloud thunder lightning harvest winter summer spring autumn "
    "silver golden copper iron crystal"
).split()


def make_text(words: int, code: str) -> str:
    out = [f"REGISTRO INICIAL. El código secreto de acceso es {code}. No lo olvides.\n"]
    for i in range(words):
        a = WORDS[(i * 7 + 3) % len(WORDS)]
        b = WORDS[(i * 13 + 5) % len(WORDS)]
        c = WORDS[(i * 29 + 11) % len(WORDS)]
        out.append((f"\nBloque {i}: " if i % 12 == 0 else " ") + f"{a} {b} {c}.")
    out.append("\n\nFIN DEL REGISTRO. ¿Cuál es el código secreto de acceso que apareció al principio? Responde solo con el código.\n")
    return "".join(out)


def count(base: str, model: str, text: str) -> int:
    # Strata / Anthropic-compatible endpoint.
    try:
        r = requests.post(
            f"{base}/v1/messages/count_tokens",
            json={"model": model, "messages": [{"role": "user", "content": text}]},
            timeout=300,
        )
        if r.ok:
            return int(r.json()["input_tokens"])
    except requests.RequestException:
        pass
    # llama.cpp and other OpenAI-compatible servers.
    for payload in (
        {"content": text, "add_special_tokens": False},
        {"prompt": text, "add_special_tokens": False, "model": model},
        {"prompt": text, "add_special_tokens": False},
    ):
        try:
            r = requests.post(f"{base}/tokenize", json=payload, timeout=300)
            if not r.ok:
                continue
            d = r.json()
            for key in ("count", "n_tokens"):
                if isinstance(d.get(key), int):
                    return d[key]
            for key in ("tokens", "input_ids"):
                if isinstance(d.get(key), list):
                    return len(d[key])
        except requests.RequestException:
            continue
    raise RuntimeError("no tokenizer endpoint available")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:7860")
    ap.add_argument("--model", default="qwen4")
    ap.add_argument("--tokens", type=int, default=505000)
    ap.add_argument("--code", default="TITAN-8842-ZP")
    ap.add_argument("--max-tokens", type=int, default=48)
    ap.add_argument("--out", default="results/longctx.json")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")

    words = max(1000, int(args.tokens / 5.52))
    text = make_text(words, args.code)
    n = count(base, args.model, text)
    for _ in range(2):
        if abs(n - args.tokens) <= max(1000, args.tokens * 0.005):
            break
        words = max(1000, int(words * args.tokens / n))
        text = make_text(words, args.code)
        n = count(base, args.model, text)
    print(f"prompt_tokens={n} target={args.tokens} words={words}", flush=True)

    payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": text}],
        "max_tokens": args.max_tokens,
        "temperature": 0,
        "reasoning_effort": "off",
        "stream": False,
    }
    t0 = time.time()
    r = requests.post(f"{base}/v1/chat/completions", json=payload, timeout=1800)
    wall = time.time() - t0
    r.raise_for_status()
    data = r.json()
    content = data["choices"][0]["message"].get("content") or ""
    result = {
        "target_tokens": args.tokens,
        "prompt_tokens": n,
        "wall_s": round(wall, 3),
        "code": args.code,
        "code_ok": args.code in content,
        "content": content,
        "usage": data.get("usage"),
        "timings": data.get("timings"),
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({k: result[k] for k in ("prompt_tokens", "wall_s", "code_ok")}, ensure_ascii=False))
    if not result["code_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
