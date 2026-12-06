# Qwen4-35B-A3B: SGLang DFlash2 vs Strata GGUF on one RTX 5090

Measured **2026-12-04** on the RTX 5090 32 GB, same synthetic prompt and the
same 100 GSM8K questions. Same model id (`qwen4`) and port (7860).

> **Note:** the SGLang weights (`Qwen4-35B-A3B-NVFP4`, `Dflash2`) were deleted
> after measuring to free disk. The numbers are historical; reproducing SGLang
> requires downloading them again.

## What was compared

| | SGLang DFlash2 32K | SGLang DFlash2 52K | Strata 512K |
|---|---|---|---|
| Model | NVFP4 RadixArk | NVFP4 RadixArk | GGUF UD-IQ4_XS Unsloth |
| KV | BF16 | FP8 | int8 |
| Speculative | DFlash2 block 8 | DFlash2 block 8 | MTP Q4_0 + 40,525 draft vocab |
| Context | 31,680 | 52,352 | **524,288** |
| Requests | 4 | 4 | 1 (2/4 slots with batch) |
| VRAM | 31,535 MiB | 31,559 MiB | 29,474 MiB with vision |

## Single-stream

| Test | DFlash2 32K | DFlash2 52K | Strata 512K |
|---|---:|---:|---:|
| 2K/256 TTFT | **0.268 s** | — | 0.431 s |
| 2K/256 decode | 274.3 | — | **452.4** |
| 8K/256 TTFT | **0.652 s** | 0.637 s | 1.138 s |
| 8K/256 decode | 295.3 | 288.3 | **477.5** |
| 32K/256 TTFT | no fit | **2.851 s** | 4.207 s |
| 32K/256 decode | no fit | 248.7 | **451.1** |
| 64K/256 | no fit | no fit | **8.241 s / 442.3** |
| GSM8K 100 | **98/100** | **98/100** | **98/100** |
| Vision/tools | yes | yes | yes |

**Reading:** Strata decodes **+60–80%** faster and reaches 512K, but SGLang has
better long-prompt TTFT (2.85 s at 32K vs 4.21 s) and faster prefill
(~11k vs ~6.7–7.7k tok/s). For short answers SGLang can win end-to-end; for
long decodes or context >52K, Strata.

## Concurrency

| Test | SGLang DFlash2 | Strata |
|---|---:|---:|
| c=4, 2K/256 | **447–460 tok/s** | — |
| c=4, 8K/256 | — | 121.8 tok/s |
| c=2, 8K/256 | — | 122.1 tok/s |

Strata opens the slots but does not scale: ~122 tok/s aggregate with 2 or 4
slots. SGLang DFlash2 holds 447–460 tok/s with 4 requests. **For concurrent
agents, SGLang.**

## Recommendation

- **One user / maximum context / long decode:** Strata 512K + YaRN.
- **Four clients / agents / throughput:** SGLang DFlash2 (32K BF16 or 52K FP8).
- **Quality:** tie at 98/100 on GSM8K; Strata uses IQ4_XS + `--compat-bf16`,
  SGLang uses NVFP4 with BF16/FP8 KV.
- **Vision/tools/reasoning:** both validated.

Historical raw results: `results/` of this repository (Strata) and
`results/sglang/` (DFlash2, MTP, tuning, quality).
