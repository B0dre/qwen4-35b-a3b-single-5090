#!/usr/bin/env python3
"""El pack de Qwen4 exporta pre=qwen4; server.py mapea esa regla como qwen35."""
import json
import sys

p = sys.argv[1]
d = json.load(open(p, encoding="utf-8"))
if d.get("pre") == "qwen4":
    d["pre"] = "qwen35"
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
    print(f"tokenizer pre: qwen4 -> qwen35 en {p}")
