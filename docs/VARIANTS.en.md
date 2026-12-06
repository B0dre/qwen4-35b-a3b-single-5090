# Qwen4-35B-A3B 256K: IQ4_XS vs Q4_K_XL on the custom 0.1.73 engine

Measured on **2026-12-04** with Strata `qwen4-opt` 0.1.73, same context and
flags. Goal: decide whether `UD-Q4_K_XL` is worth it over `UD-IQ4_XS` at 256K
with vision and tools.

> Official 0.2.26 update: with the official 0.1.74 engine, Q4_K_XL made
> **99/100** (3/3) vs **98/100** for IQ4_XS, was ~5% faster at 2–32K, ~5% slower
> at 64K and used +4 GB. Loop did not improve GSM8K and was ~2.5× slower. See
> [OFFICIAL-0.2.26.en.md](OFFICIAL-0.2.26.en.md). The conclusion below applies
> to the **custom 0.1.73 build**.

## Identical configuration

| | IQ4_XS | Q4_K_XL |
|---|---|---|
| Profile | `server-256k.json` | `server-256k-q4kxl.json` |
| Context | 262,144 | 262,144 |
| KV | int8 | int8 |
| Prefill | 1024 | 1024 |
| MTP | Q4_0 + draft vocab | Q4_0 + draft vocab |
| Vision | GPU | GPU |
| Tools | yes | yes |
| Experts in VRAM | 16.25 GiB | 19.92 GiB |

## Speed (c=1, 256 tokens)

| Test | IQ4_XS | Q4_K_XL | Delta |
|---|---:|---:|---:|
| 2K TTFT | 0.430 s | 0.433 s | +0.7% |
| 2K decode | 408.1 tok/s | **426.3 tok/s** | +4.5% |
| 8K TTFT | **1.284 s** | 1.296 s | +0.9% |
| 8K decode | 428.2 tok/s | **433.3 tok/s** | +1.2% |
| 32K TTFT | **4.641 s** | 4.771 s | +2.8% |
| 32K decode | **452.8 tok/s** | 443.9 tok/s | −2.0% |
| 64K TTFT | **8.843 s** | 9.112 s | +3.0% |
| 64K decode | **423.9 tok/s** | 403.4 tok/s | −4.8% |
| Peak VRAM | **24,531 MiB** | 28,607 MiB | **+4,076 MiB** |

2K/8K: 3 prompts. 32K/64K: mean of 3 prompts; the first 1-prompt run gave an
anomalous 32K for Q4 and was repeated.

## GSM8K 100

| | IQ4_XS | Q4_K_XL |
|---|---:|---:|
| Correct | **98/100** | **98/100** |
| Parse failures | 0 | 0 |
| Wall | **79.8 s** | 83.9 s |
| Failures | #42, #63 | #42, #56 |

Both fail **#42** (answer 240, gold 150). IQ4_XS fails #63 (30, gold 45);
Q4_K_XL fails #56 (16.5, gold 16). Net: **tie**.

## Vision, tools and reasoning

Both passed the full smoke: image "42" → `42`; parallel `get_weather` Madrid +
`get_time` Paris with valid JSON; reasoning off/low/high.

## Conclusion (custom 0.1.73)

**On the custom build, Q4_K_XL is not worth it at 256K.** GSM8K is the same
(98/100), there is no consistent speed gain, and it costs **+4 GB of VRAM**;
at 32K/64K it is slightly slower. Q4_K_XL at 512K would likely not fit.

IQ4_XS stays the daily driver at 256K and 512K. Q4_K_XL is kept as an optional
quality profile only; the official 0.2.26 comparison is a separate story.

## Reproduce

```bash
cd /home/server/models/qwen4-strata
./compare-256k.sh
```

Raw receipts: `results/256k/` and `results/q4kxl-256k/`.
