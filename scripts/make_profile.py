#!/usr/bin/env python3
"""Genera un perfil STRP v1 con todos los pares (40 capas x 256 expertos)."""
import argparse
import struct

MAGIC = b"STRP"
VERSION = 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--layers", type=int, default=40)
    ap.add_argument("--experts", type=int, default=256)
    a = ap.parse_args()
    n = a.layers * a.experts
    table = [[-1] * a.experts for _ in range(a.layers)]
    with open(a.out, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<5I", VERSION, a.layers, a.experts, n, n))
        slot = 0
        for layer in range(a.layers):
            for expert in range(a.experts):
                f.write(struct.pack("<HH", layer, expert))
                table[layer][expert] = slot
                slot += 1
        for layer in range(a.layers):
            f.write(struct.pack("<%di" % a.experts, *table[layer]))
    print(f"wrote {a.out}: {a.layers}x{a.experts} = {n} pairs")


if __name__ == "__main__":
    main()
