# llama.cpp + IQ3_XXS GSQ-RCO at 1M

Test of **`ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` IQ3_XXS** with
**llama.cpp b13026** (the build after the Qwen4 merge, `4f96610ea`), text-only.
RTX 5090 32 GB, **2026-12-06**.

## Setup

- Model: `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf`, 15,537,914,144 B
  (`187f5736…`).
- N-gram table: `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf`, 21,760,487,616 B
  (`537fac73…`), symlinked as `...-00002-of-00002.gguf`.
- llama.cpp b13026, CUDA 13.5 runtime, `-ngl 99`, Flash Attention on.
- Context **1,048,576**, `--parallel 1`.
- KV: **q4_0 on GPU** (`-ctk q4_0 -ctv q4_0`) for 1M. KV q8_0 on GPU fits at
  256K; our first 1M attempt with q8_0/default slots OOM'd, so 1M was measured
  with q4_0. KV in RAM (`-nkvo`) works but is unusable (below).
- Text only: no mmproj/vision was used.

The 1M run uses **24,567 MiB of VRAM** and leaves ~8 GB free; the 256K run
uses 18,719 MiB.

## Speed

| Context / KV | 2K TTFT / decode | 8K | 32K | 64K | VRAM |
|---|---:|---:|---:|---:|---:|
| 256K, KV q8_0 GPU | 0.394 s / **188.0** | 1.117 / **183.4** | 4.187 / **163.6** | 8.452 / **144.1** | 18,719 MiB |
| **1M, KV q4_0 GPU** | 0.500 / **184.6** | 1.509 / **179.0** | 5.698 / **161.8** | 11.603 / **141.0** | **24,567 MiB** |
| 1M, KV q8_0 GPU | 0.504 / **186.2** | — | — | 11.743 / **142.7** | 30,967 MiB |

Decode is tok/s; bench is 3 prompts, 256 output tokens, `reasoning_effort=off`.

### Long context

| Test | Prompt | TTFT | Prefill | Decode (11-token answer) |
|---|---:|---:|---:|---:|
| 505K, cold | 505,372 tok | 126.5 s | **4,013.8 tok/s** | 52.8 tok/s |
| 1M, cold | 999,924 tok | **333.7 s** (5m34s) | **3,002.9 tok/s** | **32.0 tok/s** |
| 1M, 505K prefix cached | 999,924 tok | 208.6 s | 2,380.5 tok/s on 494,807 new | 31.7 tok/s |
| 1M, cold, KV q8_0 | 999,924 tok | 335.8 s | 2,987.6 tok/s | 31.8 tok/s |

**KV q8_0 at 1M** fits with `--parallel 1` (30,967 MiB) but is not better: 335.8 s
and 31.8 tok/s vs 333.7 s / 32.0 for q4_0, for 6.4 GB more VRAM. Use q4_0 for
1M.

The 1M needle was exact (`TITAN-8842-ZP`). The 11-token decode is a short
sample; the 64K sustained 256-token decode is **141.0 tok/s**.

### KV in RAM is not viable

With q8_0 KV in RAM (`-nkvo`) the 1M context is exact but decode collapses to
**1.7 tok/s** and prefill to ~700 tok/s. Do not use that path; use q4_0 KV in
VRAM for 1M.

## Quality

GSM8K 100, same protocol, seed 42, greedy, reasoning high:

| Model | GSM8K | Failures | Wall |
|---|---:|---|---:|
| IQ3_XXS + llama.cpp | **98/100** | #42, #47 | 146.7 s |
| Strata IQ4_XS 1M | 98/100 | #42, #47 | — |
| Strata Q4_K_XL 1M | **99/100** | #42 | — |

The model card reports 99.6% of the base model on AIME25/GPQA-D/LCB v6; on our
GSM8K it ties IQ4_XS at 98/100. The full 100-question receipt is
`results/llama-iq3xxs-1m-q4kv/gsm8k-100.json`.

## How it compares

| | llama.cpp IQ3_XXS 1M | Strata Q4 1M | Strata IQ4 1M | Custom IQ4 512K |
|---|---:|---:|---:|---:|
| Prefill 1M | **3,003 tok/s** | 2,324 | 2,375 | — |
| TTFT 1M | **333.7 s** | 430.2 s | 421.0 s | 75.7 s @505K |
| Decode 64K | 141.0 | 336.8 | 319.0 | 442.3 |
| Decode 1M (11 tok) | 32.0 | 161.1 | 174.9 | — |
| GSM8K | 98/100 | **99/100** | 98/100 | 98/100 |
| VRAM 1M | **24,567 MiB** | 31,932 | 24,317 | 29,474 @512K |
| Vision | no | yes | yes | yes |

**Reading:** IQ3_XXS + llama.cpp is the **fastest 1M prefill** we measured
(3.0k tok/s cold, 5m34s TTFT) and leaves 8 GB VRAM, but its **decode is much
slower** (32 tok/s on the 1M needle, 141 tok/s at 64K) and it is text-only. The
official Strata 1M decodes 5× faster on the needle but takes 7 min to prefill;
the custom IQ4 512K is the speed king if 512K is enough.

## Reproduce

```bash
cd /home/server/models/qwen4-35b-a3b-single-5090
LLAMA_ROOT=/home/server/models/llama.cpp-b13026 \
  ./scripts/llama_iq3xxs_server.sh 1m
# then:
./scripts/bench_qwen4.py ...  # or run.sh bench? see the script header
```

The engine is pinned to llama.cpp **b13026**; older builds fail with
`unknown pre-tokenizer type: 'qwen4'`.
