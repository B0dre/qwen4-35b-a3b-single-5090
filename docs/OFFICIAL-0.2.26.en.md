# Qwen4-35B-A3B 256K on official Strata 0.2.26: IQ4_XS vs Q4_K_XL + Loop

Measured with the **official 0.1.74 engine** (release 0.2.26), 256K, int8 KV,
prefill 1024, GPU vision, tools and MTP (except where Loop disables it).
RTX 5090 32 GB, **2026-12-04**.

## Profiles

| Profile | Model | Loop | MTP |
|---|---|---|---|
| `iq4-256k` | UD-IQ4_XS | off | on |
| `iq4-256k-loop` | UD-IQ4_XS | on | off |
| `q4-256k` | UD-Q4_K_XL | off | on |
| `q4-256k-loop` | UD-Q4_K_XL | on | off |

## GSM8K 100

| Profile | Correct | Failures | Wall |
|---|---:|---|---:|
| `iq4-256k` | **98/100** | #42, #47 | 68.5 s |
| `iq4-256k-loop` | **98/100** | #42, #47 | 170.8 s |
| `q4-256k` | **99/100** | #42 | **71.2 s** |
| `q4-256k-loop` | **98/100** | #42, #47 | 187.8 s |

`q4-256k` was repeated **3 times: 99/100 every time**, always failing only #42.
`iq4-256k` was repeated **3 times: 98/100 every time**, failing #42 and #47.
The Q4 gain is real but small: **+1 question**, not the ~15% that was claimed.
Loop did not recover #47.

## Speed (c=1, 256 tokens)

| Test | IQ4_XS | Q4_K_XL | Delta |
|---|---:|---:|---:|
| 2K TTFT | **0.404 s** | 0.428 s | +5.9% |
| 2K decode | 375.7 tok/s | **399.4 tok/s** | +6.3% |
| 8K TTFT | **1.280 s** | 1.289 s | +0.7% |
| 8K decode | 386.5 tok/s | **409.3 tok/s** | +5.9% |
| 32K TTFT | **4.639 s** | 4.830 s | +4.1% |
| 32K decode | 383.5 tok/s | **401.6 tok/s** | +4.7% |
| 64K TTFT | **8.699 s** | 8.903 s | +2.3% |
| 64K decode | **357.4 tok/s** | 339.1 tok/s | −5.1% |
| Peak VRAM | **25,807 MiB** | 29,883 MiB | **+4,076 MiB** |

Q4_K_XL is slightly faster at 2K/8K/32K and slightly slower at 64K; TTFT is
slightly worse. VRAM is the big cost: at 256K it leaves only ~2.3 GB free vs
~6.4 GB for IQ4_XS.

### Loop

The speed bench uses `reasoning_effort=off`, and Loop is bypassed with Effort
Off; the Loop profile also starts **without MTP**. The decode numbers for Loop
profiles therefore measure the missing MTP, not the Loop cost. The real cost is
visible in GSM8K with high reasoning: **170.8 s / 187.8 s** vs **68.5 s / 71.2 s**.
Loop does not improve this test and multiplies latency by ~2.5.

## Official vs custom 0.1.73

With the custom `qwen4-opt` 0.1.73 build, IQ4_XS 256K did 408/428/451/424 tok/s
(2K/8K/32K/64K). The official 0.1.74 engine, same config, does 376/387/384/357.
**The official engine is ~8–16% slower in single-stream** on this machine; the
release says performance upgrades are coming in the next update.

## Conclusion

- **Quality:** Q4_K_XL wins by **1 question** (99 vs 98), consistent over 3 runs.
  Not a 15% gain; marginal.
- **Speed:** Q4_K_XL wins ~5% at 2–32K, loses ~5% at 64K and uses +4 GB.
- **Context:** we later validated 512K and 1M: both quants retrieve 1M exactly.
  Q4_K_XL 1M scores 99/100 but sits at 31.9 GB (the edge); IQ4_XS 1M scores
  98/100 with 24.3 GB. See [OFFICIAL-LONG.en.md](OFFICIAL-LONG.en.md).
- **Loop:** no GSM8K gain and ~2.5× slower; not worth it for general use.
- **Migration:** the official 0.1.74 engine is slower than the custom 0.1.73
  build. Do not migrate the daily driver yet.

**Recommendation:** keep the custom build + IQ4_XS as the daily driver (speed
and 512K). Use official Q4_K_XL 256K/1M as a maximum-quality profile if +1
GSM8K justifies +4 GB and lower speed; for 1M with headroom, use IQ4_XS. Park
Loop until there is a performance update or a harder benchmark that shows its
value.

## Reproduce

```bash
cd /home/server/models/strata-official-0.2.26
./compare-official-256k.sh
# quality verification:
# results/official/verify-256k/{q4-256k,iq4-256k}/gsm8k-run{1,2,3}.json
```
