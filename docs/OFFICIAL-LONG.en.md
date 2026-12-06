# Official Strata 0.2.26: 512K and 1M validation

Official `strata` 0.1.74 engine, **no YaRN** (the GGUF build is native 1M),
`--kv-resident 20480`, int8 KV, prefill 1024, MTP, GPU vision and tools.
RTX 5090 32 GB, **2026-12-06**.

## Results

| Profile | GSM8K | Needle | 2K TTFT / decode | 8K | 32K | 64K | Peak VRAM |
|---|---:|---|---:|---:|---:|---:|---:|
| `official-q4-512k` | **99/100** | 505,372 tok, 145.9 s | 0.499 s / 370.0 | 1.545 / 372.3 | 5.787 / 372.1 | 17.194 / **198.5** | 31,132 MiB |
| `official-iq4-512k` | **98/100** | 505,372 tok, 147.6 s | 0.507 / 359.7 | 1.542 / 395.0 | 5.659 / 371.9 | 11.683 / 333.1 | 27,054 MiB |
| `official-q4-1m` | **99/100** | **999,923 tok, 431.0 s** | 0.617 / 365.8 | 1.852 / 329.8 | 6.742 / 349.9 | 13.633 / 336.8 | **31,932 MiB** |
| `official-iq4-1m` | **98/100** | **999,923 tok, 421.7 s** | 0.593 / 353.7 | 1.738 / 362.4 | 6.385 / 357.2 | 13.217 / 319.0 | 24,317 MiB |

Decode is tok/s; TTFT is seconds. Bench uses 3 prompts and 256 output tokens,
`reasoning_effort=off`. Quality is the same 100 GSM8K questions, seed 42,
greedy, reasoning high. Vision (`42` → `42`), parallel tools and reasoning
off/low/high passed on all four profiles.

### Speed at 1M

| Profile | Prefill | TTFT / first answer | Decode (11-token needle) | Decode at 64K (256 tok) |
|---|---:|---:|---:|---:|
| `q4-1m` | **2,324.5 tok/s** | **430.2 s** (7m10s) | 161.1 tok/s | 336.8 tok/s |
| `iq4-1m` | **2,375.4 tok/s** | **421.0 s** (7m01s) | 174.9 tok/s | 319.0 tok/s |

The 1M decode is a short 11-token sample; the 64K column is the sustained
256-token bench. Both 1M prompts were 999,924 real tokens and returned the
secret exactly. The full request took 431.0 s (Q4) / 421.7 s (IQ4).

## What the numbers mean

- **1M is real.** Both quants retrieved a code buried at the start of a
  **999,923-token** prompt exactly. Q4 took 431.0 s; IQ4 421.7 s.
- **Q4_K_XL is +1 GSM8K everywhere** (99 vs 98), consistent with the 256K
  runs. It fixes #47; both fail #42.
- **Q4_K_XL 1M is at the VRAM edge:** 31,932 MiB peak on a 32,607 MiB card.
  The vision smoke still passed, but any other GPU process would break it.
- **IQ4_XS 1M is the safer 1M profile:** 24,317 MiB, 98/100.
- **The official engine is slow versus the custom 0.1.73 build:** the custom
  512K profile retrieved 505K in **75.7 s**; the official 512K takes **~146 s**
  and 1M takes **~422–431 s**. Official prefill is ~2.3–3.5k tok/s here vs
  ~6.7k custom.
- The Q4 512K 64K cell (**198.5 tok/s**, 31.1 GiB) is an outlier consistent
  with memory pressure; IQ4 512K at 64K is 333.1 tok/s. Q4 1M at 64K is
  336.8 tok/s.

## Recommendation

- **Daily driver:** custom 0.1.73 + IQ4_XS 512K (faster, 6.4 GB headroom).
- **1M quality profile:** official Q4_K_XL 1M (99/100) if the 5090 is free;
  otherwise official IQ4_XS 1M (98/100, 24.3 GB).
- **Do not use official 1M as a concurrent server:** Q4 is already at 31.9 GB
  and the engine is single-user in this recipe.
- **No YaRN needed** on the official engine: the GGUF build is native 1M.

## Reproduce

```bash
cd /home/server/models/qwen4-35b-a3b-single-5090
./scripts/compare-official-long.sh
```

Receipts: `results/official-long/<profile>/` (bench, GSM8K, needle).
