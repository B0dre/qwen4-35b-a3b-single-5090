#!/usr/bin/env python3
"""Smoke completo: visión, tools con thinking y parallel tool calls."""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys

import requests
from PIL import Image, ImageDraw, ImageFont


def post(base: str, payload: dict, timeout: float = 300.0) -> dict:
    r = requests.post(f"{base}/v1/chat/completions", json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()


def make_image(text: str = "42") -> str:
    img = Image.new("RGB", (512, 512), "white")
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 280
        )
    except Exception:
        font = ImageFont.load_default()
    box = d.textbbox((0, 0), text, font=font)
    d.text(
        ((512 - (box[2] - box[0])) / 2, (512 - (box[3] - box[1])) / 2),
        text,
        fill="black",
        font=font,
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:7860")
    ap.add_argument("--model", default="qwen4")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")
    ok = True

    print("[1] visión: imagen con el número 42")
    img = make_image("42")
    r = post(base, {
        "model": args.model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": "¿Qué número aparece en la imagen? Responde solo el número."},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}},
            ],
        }],
        "reasoning_effort": "off",
        "temperature": 0.0,
        "max_tokens": 64,
    })
    content = (r["choices"][0]["message"].get("content") or "").strip()
    print("content:", repr(content[:200]))
    if "42" not in content:
        print("AVISO: la visión no devolvió 42")
        ok = False

    tools = [
        {"type": "function", "function": {
            "name": "get_weather",
            "description": "Get current weather",
            "parameters": {"type": "object", "properties": {
                "location": {"type": "string"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
            }, "required": ["location"], "additionalProperties": False},
        }},
        {"type": "function", "function": {
            "name": "get_time",
            "description": "Get current time in a city",
            "parameters": {"type": "object", "properties": {
                "location": {"type": "string"},
            }, "required": ["location"], "additionalProperties": False},
        }},
    ]

    print("\n[2] tool call con thinking (required)")
    r = post(base, {
        "model": args.model,
        "messages": [{"role": "user", "content": "Consulta el tiempo en Madrid y la hora en París."}],
        "tools": tools,
        "tool_choice": "required",
        "parallel_tool_calls": True,
        "reasoning_effort": "high",
        "temperature": 0.0,
        "max_tokens": 512,
    })
    msg = r["choices"][0]["message"]
    calls = msg.get("tool_calls") or []
    print("reasoning chars:", len(msg.get("reasoning_content") or ""))
    print("tool_calls:", json.dumps(calls, ensure_ascii=False)[:800])
    if not calls:
        print("AVISO: sin tool call")
        ok = False
    for c in calls:
        try:
            json.loads(c["function"]["arguments"])
        except Exception as e:
            print("JSON inválido:", e)
            ok = False

    print("\n[3] niveles de reasoning")
    for effort in ("off", "low", "high"):
        r = post(base, {
            "model": args.model,
            "messages": [{"role": "user", "content": "¿Cuánto es 17 × 23? Responde breve."}],
            "reasoning_effort": effort,
            "temperature": 0.0,
            "max_tokens": 256,
        })
        m = r["choices"][0]["message"]
        print(effort, "reasoning_chars=", len(m.get("reasoning_content") or ""),
              "content=", repr((m.get("content") or "")[:80]))

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
