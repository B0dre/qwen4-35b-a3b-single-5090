# Qwen4-35B-A3B on official Strata 0.2.29 (engine 0.1.77): 512K, new MTP, DFlash2 and GSQ-RCO

Measured on one **RTX 5090 32 GB** (`sm_120`, 575 W), **2026-12-08**, with the
official **Strata 0.2.29 / engine 0.1.77** (CUDA 13.0 package), Qwen4-35B-A3B
`UD-IQ4_XS`, 512K context, int8 KV, GPU vision, tools and the **new Qwen MTP**
from 2026-12-07.

This is the follow-up to [OFFICIAL-0.2.26.en.md](OFFICIAL-0.2.26.en.md) and the
custom `qwen4-opt` 0.1.73 recipe in the main README.

## What changed in 0.2.29

- Engine **0.1.77** for NVIDIA (Linux/Windows), release **0.2.29**.
- **New MTP draft layer from Qwen** (2026-12-07): the release reports +6–13 %
  decode with byte-identical answers.
- **DFlash2** is now an opt-in drafter for Qwen4 (RadixArk checkpoint,
  `--draft-tap block-input`), not the default.
- **GSQ-RCO** builds (IQ2_S, IQ3_XXS, IQ3_S) are supported by the engine.
- The merged Qwen4 CUDA stack (PR #8211) brings much faster prefill: the
  release/PR reports up to ~19.3k tok/s at 32K and up to ~2.19k tok/s in
  Wide-64 JSON edits on a 5090. Those are peak, workload-specific numbers, not
  normal chat decode.

## Final 512K profile

| Item | Value |
|---|---|
| Model | `UD-IQ4_XS` trunk40 + PLE shard 2 |
| Engine | official `strata` **0.1.77** |
| Context / KV | **524,288** / `int8` |
| Prefill chunk | **4096** |
| MTP | new Qwen MTP, Q8_0 native, **40,525-token English draft vocab**, `--spec 4 --spec-min-p 0.5` |
| Vision | `strata-vision`, elastic GPU |
| VRAM | **28,129 MiB** (4.2 GB free, vision unloaded) |
| Quality | **GSM8K 100: 99/100** (only #42; 0 parse failures) |
| API id | `qwen4-35b-a3b-ud-iq4_xs`; the server also accepts `qwen4` |

The MTP runtime is built from
`MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` (SHA-256 `09ee7b…`, the 2026-12-07 file) with
`tools/qwen4_mtp_rt.py --experts native`.

## Speed at 512K

One request at a time, 256 generated tokens (except where noted), temperature 0,
reasoning off. The prompt is a synthetic long record with a unique code; every
run starts cold.

| Context | Prompt tokens | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---:|---:|---:|
| 64K | 64,894 | **4.85 s** | **13,381** | **397.1** |
| 131K | 130,584 | 11.92 s | 10,958 | 364.1 |
| 256K | 261,975 | 21.98 s | **11,921** | 353.5 |
| 384K | 393,368 | 37.22 s | 10,569 | 216.3 (126 tokens) |
| 505K | 505,415 | 53.42 s | 9,461 | 124.5 |

**505K needle:** 505,374 tokens, **49.1 s**, 10,362 tok/s prefill, answer exact.

The 384K row generated 126 tokens (the model stopped earlier); its decode is not
a full 256-token sample. The 505K decode is a full 256-token sustained run.

### Prefill chunk 1024 vs 4096

The old profile used `--prefill 1024`; the 0.1.77 default for Qwen4 is 4096.

| Context | 1024: prefill / decode | 4096: prefill / decode | Prefill gain |
|---|---:|---:|---:|
| 64K | 9,580 / 362.6 | **13,381 / 397.1** | **+39.7 %** |
| 131K | 9,350 / 368.6 | 10,958 / 364.1 | +17.2 % |
| 256K | 8,784 / 345.1 | **11,921 / 353.5** | **+35.7 %** |
| 384K | 8,065 / 296.0 | 10,569 / 216.3 | +31.0 % |
| 505K | 7,537 / 159.2 | 9,461 / 124.5 | +25.5 % |

`4096` is the clear winner for prefill and is what Control uses. `8192` was not
used because the project documents that it can change long answers.

### Versus the custom 0.1.73 512K

The old custom `alesha-pro/Strata` `qwen4-opt` 0.1.73 profile measured:

| Context | 0.1.73 prefill | 0.1.73 decode | 0.1.77 prefill | 0.1.77 decode |
|---|---:|---:|---:|---:|
| 64K | 7,733 | **442.3** | **13,381** | 397.1 |
| 131K | 7,452 | 370.4* | **10,958** | 364.1 |
| 256K | 6,888 | 275.6* | **11,921** | **353.5** |
| 384K | 6,689 | 280.0* | **10,569** | 216.3 |
| 505K | 6,588 | 319.6* | **9,461** | 124.5 |

\*The old 131K–505K decode numbers were measured with only **7 generated
tokens**; they are short samples, not sustained decode. The 0.1.77 rows are
256-token runs. The 64K row is the only clean 256-token A/B: **0.1.73 still wins
short-context decode** (442 vs 397), while **0.1.77 wins prefill by 73 %**.

At 505K the old official 0.2.26 IQ4_XS needle took **147.6 s**; the new 0.1.77
takes **49.1 s** (~3× faster). That is the real upgrade for long prompts.

## DFlash2 (opt-in) — not better here

The Qwen4 DFlash2 pack (RadixArk, Q4_0 + Q4_0 selector) was downloaded and
packed by the official tool (213 MB). At 64K, text prompt:

| Drafter | Prefill | Decode | Drafts accepted |
|---|---:|---:|---:|
| MTP, spec 4 | 9,580 | **362.6** | 120 / 265 |
| DFlash2, spec 8, conf 0.5 | 9,829 | 339.3 | 103 / 214 |
| DFlash2, spec 8, conf 0.35 | 9,722 | 327.2 | 113 / 269 |
| DFlash2, short code, warm | — | 444–463 | 156 / 304 |

DFlash2 is **slower than MTP on free-form text** and only ties it on short code.
MTP stays the default. The 2,000 tok/s headlines are Wide-64 JSON edits with
prompt lookup, not normal chat.

## GSQ-RCO IQ3_S (16.6 GB) — lower VRAM, slower decode

The official engine loads ISTA-DASLab's **GSQ-RCO IQ3_S** (16.6 GB) natively,
with its in-file `blk.40` MTP (Q4_K, 432 MB) and the Q8_0 ngram table:

| Context | Prefill | Decode | VRAM |
|---|---:|---:|---:|
| 64K | 11,372 (cold) / **12,428** (warm) | 121.1 / **195.4** | **23,497 MiB** |
| 256K | 11,316 | 137.9 | 23,497 MiB |
| 505K | 9,545 | 136.6 | 23,497 MiB |

It leaves **8.6 GB free** and passes vision/tools/reasoning, but its decode is
**~2× slower than IQ4_XS at 64K** and ~2.5× slower at 256K. It is a low-VRAM
option, not the daily driver.

## Quality

- **GSM8K 100: 99/100**, only question **#42**; 0 parse failures, 61.3 s wall,
  239.6 output tokens on average (same 100 questions, seed 42, greedy,
  reasoning high, concurrency 1).
  The custom 0.1.73 and the official 0.2.26 IQ4 both scored **98/100** (#42 and
  #47); the new 0.1.77 fixes **#47**. The one remaining failure, #42, is shared
  by every profile.
- **505K needle:** exact (`NEEDLE-505K-0177`).
- **Vision:** image “42” → `42`.
- **Tools:** parallel `get_weather(Madrid)` + `get_time(Paris)`, valid JSON.
- **Reasoning:** off / low / high all correct.

## Verdict

- **New daily driver: official 0.2.29 / engine 0.1.77**, IQ4_XS, 512K, MTP,
  `--prefill 4096`. It is the supported upstream, has the new MTP, DFlash2 and
  GSQ-RCO, its prefill is **40–73 % faster** than the custom 0.1.73, and GSM8K
  is **99/100** (the best IQ4_XS result we have measured).
- **Custom 0.1.73 remains the short-context decode king** (442 vs 397 tok/s at
  64K). Keep it as a fallback if you mostly chat at <64K and want the last 10 %.
- **DFlash2 is not worth it for this model/use**; MTP is faster on text.
- **GSQ-RCO IQ3_S is a low-VRAM option**, not a speed upgrade.

## Reproduce

```bash
cd /home/server/models/strata-official-0.2.26
./run.sh iq4-512k-0177-en-p4096
# health, models, smoke:
curl -s http://127.0.0.1:7860/health
python3 /home/server/models/qwen4/smoke_full.py \
  --base-url http://127.0.0.1:7860 --model qwen4

# long context + needle:
python3 /home/server/models/qwen4-35b-a3b-single-5090/scripts/longctx.py \
  --base-url http://127.0.0.1:7860 --model qwen4 \
  --tokens 505000 --code NEEDLE-505K-0177 --max-tokens 32

# GSM8K 100:
python3 /home/server/models/qwen4-35b-a3b-single-5090/scripts/eval_gsm8k.py \
  --base-url http://127.0.0.1:7860 --model qwen4 \
  --data /home/server/models/qwen4/data/gsm8k_test.jsonl \
  --limit 100 --seed 42 --max-tokens 1024 \
  --reasoning-effort high --concurrency 1
```

Raw JSON: [`../results/strata-0.2.29-0177/`](../results/strata-0.2.29-0177/).
Configs: [`../configs/official-0.2.29/`](../configs/official-0.2.29/).
