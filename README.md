# Qwen4-35B-A3B Single-5090 Recipe (RTX 5090 32 GB, SM120)

![Qwen4-35B-A3B Single-5090 benchmark card](assets/benchmark-card.png)

Single-user serving recipe for **`Qwen/Qwen4-35B-A3B`** on one **NVIDIA RTX
5090 32 GB** (`sm_120`): **512K context**, **vision GPU**, **tool calling**,
**MTP**, and the highest single-stream decode we measured.

- **Model:** [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) `UD-IQ4_XS` (32.0 GB: shard 1 + PLE shard 2) with `MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` and `mmproj-F16.gguf`.
- **Engine:** [`alesha-pro/Strata`](https://github.com/alesha-pro/Strata) branch `qwen4-opt`, commit `3c7556d`, engine **0.1.73**, geometry `q4_lite`, CUDA 13.2, `sm_120`.
- **Context & memory:** **524,288 tokens** with int8 KV and **YaRN ×2**; 10,240/10,240 experts resident in VRAM; PLE in RAM; vision encoder elastic on GPU.
- **Verified:** **505,452-token needle exact**; **GSM8K 100: 98/100**; vision (`42` → `42`), parallel tools, reasoning off/low/high.
- **Single-stream:** **452–478 tok/s decode**, **0.43 s TTFT @ 2K**, **8.24 s @ 64K**.
- **Official 1M validated:** **999,923-token needle exact** with the official 0.2.26 engine (Q4_K_XL 431 s, IQ4_XS 422 s; prefill ~2.3k tok/s, TTFT ~7 min); custom 512K remains the faster daily driver.
- **IQ3_XXS GSQ-RCO + llama.cpp:** 1M exact with **24.6 GB VRAM**, cold prefill **3,003 tok/s**, TTFT 333.7 s, GSM8K 98/100; text-only and slower decode.

**Español:** [README.es.md](README.es.md)

> **2026-12-08 update — official Strata 0.2.29 / engine 0.1.77:** the new
> official Qwen4 engine is now the long-context daily driver. With IQ4_XS,
> 512K, the new Qwen MTP and `--prefill 4096` it does **13,381 tok/s prefill at
> 64K** (custom 0.1.73: 7,733), **397 tok/s decode at 64K** (custom: 442) and
> **GSM8K 99/100**. DFlash2 and GSQ-RCO IQ3_S were also tested; neither beats
> this profile. Full data:
> [docs/OFFICIAL-0.2.29.en.md](docs/OFFICIAL-0.2.29.en.md) /
> [es](docs/OFFICIAL-0.2.29.es.md).
>
> The headline table below is the **custom 0.1.73** profile, kept as the
> short-context decode fallback.

---

## Headline results (RTX 5090 32 GB)

All numbers have a raw JSON receipt in [`results/`](results/). Bench: one request
at a time, 256 output tokens, `reasoning_effort=off`.

| Test | TTFT | Decode tok/s | E2E tok/s |
|---|---:|---:|---:|
| 2K in / 256 out, c=1 | 0.431 s | **452.4** | 256.3 |
| 8K in / 256 out, c=1 | 1.138 s | **477.5** | 152.0 |
| 32K in / 256 out, c=1 | 4.207 s | **451.1** | 49.9 |
| 64K in / 256 out, c=1 | 8.241 s | **442.3** | 28.1 |

- **VRAM:** 27,861 MiB idle (vision unloaded) / **29,474 MiB with vision**.
- **Prefill:** 6.7–7.8k tok/s (6,709 tok/s at 505K; 7,781 tok/s at 64K).
- **64K prompt:** 63,725 real tokens; no benchmark above 64K.
- **Long context:** 505,452-token needle, **exact**, **75.7 s** TTFT (6,709 tok/s prefill).
- **Quality:** GSM8K 100, seed 42, greedy, reasoning high: **98/100**, 0 parse failures.
- **Features:** vision GPU 951 MiB (elastic), parallel tool calls, reasoning levels.
- **Batch is not the point:** 2×131K / 4×64K slots stay around **122 tok/s aggregate**; for 4 concurrent agents SGLang DFlash2 (447–460 tok/s) is much better.

### 256K profile (lower VRAM / more headroom)

The same model with a 262,144-token window, no YaRN, vision GPU, prefill 1024:

| Test | TTFT | Decode tok/s | E2E tok/s |
|---|---:|---:|---:|
| 2K | 0.430 s | 408.1 | 244.1 |
| 8K | 1.284 s | 428.2 | 137.6 |
| 32K | 4.641 s | 452.8 | 49.2 |
| 64K | 8.843 s | 423.9 | 27.2 |

VRAM **24,531 MiB**; GSM8K **98/100**. Use this profile when the 5090 is shared
with other work or when you want more free VRAM.

---

## Why this is the best recipe on one 5090

### 512K context is real, not just a configured number

The model was trained at 262,144 tokens. The 512K profile uses
`--rope-scaling yarn --rope-scale 2`; a secret code buried at the start of a
**505,452-token** prompt was retrieved exactly in **75.7 s**. Without YaRN the
engine warns that positions past 262K use unseen angles.

### IQ4_XS beats Q4_K_XL for daily use

We built and tested **UD-Q4_K_XL** too (same engine, same 256K, vision GPU):

| 256K, custom engine | IQ4_XS | Q4_K_XL |
|---|---:|---:|
| GSM8K 100 | **98/100** | **98/100** |
| 32K decode | **452.8 tok/s** | 443.9 tok/s |
| 64K decode | **423.9 tok/s** | 403.4 tok/s |
| VRAM | **24,531 MiB** | 28,607 MiB |

Q4_K_XL costs **+4 GB** and does not improve GSM8K under the custom 0.1.73
engine. It is kept as an optional profile only. Full data:
[docs/VARIANTS.en.md](docs/VARIANTS.en.md) /
[es](docs/VARIANTS.es.md).

### Official Strata 0.2.26 was tested, but is not the daily driver

The official 0.1.74 engine (release 0.2.26) supports both quants and adds the
**Loop** add-on. At 256K:

| Official 0.2.26 | IQ4_XS | Q4_K_XL |
|---|---:|---:|
| GSM8K 100 (3 runs) | 98/100 (3/3) | **99/100** (3/3) |
| 2K decode | 375.7 tok/s | **399.4** |
| 32K decode | 383.5 | **401.6** |
| 64K decode | **357.4** | 339.1 |
| VRAM | **25,807 MiB** | 29,883 MiB |

Q4_K_XL gains **one question** (it fixes #47; both fail #42) but uses +4 GB and
the official engine is **8–16% slower** than our custom 0.1.73 build in
single-stream. **Loop** (two reasoning passes) got **98/100** on both quants and
took **171–188 s** vs **68–71 s**: no gain on GSM8K, not worth it for now.

We also validated **512K and 1M** on the official engine (no YaRN; native 1M,
`--kv-resident 20480`):

| Official profile | GSM8K | Needle | 64K decode | VRAM |
|---|---:|---|---:|---:|
| `q4-512k` | **99/100** | 505,372 tok / 145.9 s | 198.5* | 31,132 MiB |
| `iq4-512k` | 98/100 | 505,372 tok / 147.6 s | 333.1 | 27,054 MiB |
| `q4-1m` | **99/100** | **999,923 tok / 431.0 s** | 336.8 | **31,932 MiB** |
| `iq4-1m` | 98/100 | **999,923 tok / 421.7 s** | 319.0 | 24,317 MiB |

\*Q4 512K at 64K is a memory-pressure outlier. **1M works exactly**, but Q4 is
at the VRAM edge and the official engine takes ~146 s for 505K vs 75.7 s for
the custom 512K. At 1M: Q4 prefill **2,324.5 tok/s**, TTFT **430.2 s**, decode
161.1 tok/s on the 11-token needle; IQ4 prefill **2,375.4 tok/s**, TTFT
**421.0 s**, decode 174.9 tok/s. The 64K columns are sustained 256-token
decodes. Full data:
[docs/OFFICIAL-0.2.26.en.md](docs/OFFICIAL-0.2.26.en.md) /
[es](docs/OFFICIAL-0.2.26.es.md) ·
[OFFICIAL-LONG.en.md](docs/OFFICIAL-LONG.en.md) /
[es](docs/OFFICIAL-LONG.es.md).

### IQ3_XXS GSQ-RCO + llama.cpp: 1M at 24.6 GB

We also tested ISTA-DASLab's **IQ3_XXS GSQ-RCO** with llama.cpp **b13026**
(Qwen4 support), the Q8_0 ngram table, KV **q4_0 on GPU**, 1M context:

| Test | IQ3_XXS + llama.cpp |
|---|---:|
| 2K / 8K / 32K / 64K decode | 184.6 / 179.0 / 161.8 / **141.0 tok/s** |
| 64K TTFT | 11.60 s |
| 505K cold needle | 505,372 tok, 126.5 s, **4,013.8 tok/s** prefill |
| 1M cold needle | **999,924 tok, 333.7 s, 3,002.9 tok/s** prefill |
| 1M decode (11-token sample) | **32.0 tok/s** |
| VRAM at 1M | **24,567 MiB** |
| GSM8K 100 | **98/100** |

This is the **fastest 1M prefill** we measured and it leaves ~8 GB VRAM, but
decode is much slower than Strata (141 tok/s at 64K, 32 tok/s on the 1M
needle), it is text-only, and it is not compatible with Strata. KV in RAM is
unusable (1.7 tok/s). KV q8_0 at 1M also fits (30.97 GB) but is not better
(335.8 s / 31.8 tok/s vs 333.7 s / 32.0); use q4_0. Full data:
[docs/LLAMA-CPP-IQ3_XXS.en.md](docs/LLAMA-CPP-IQ3_XXS.en.md) /
[es](docs/LLAMA-CPP-IQ3_XXS.es.md).

### SGLang is still the concurrency king

SGLang DFlash2 stays at 447–460 tok/s with 4 real concurrent requests at
31K–52K context. Strata's single stream is much faster and its context is much
larger, but its scheduler does not scale in this model. Choose **Strata 512K**
for one user / maximum context, **SGLang** for four agents. Full data:
[docs/SGLANG-VS-STRATA.en.md](docs/SGLANG-VS-STRATA.en.md) /
[es](docs/SGLANG-VS-STRATA.es.md).

---

## Quick start

### Hardware / software used

- NVIDIA RTX 5090 32,607 MiB, driver 595.99.02, CUDA 13.2, SM120.
- AMD Ryzen 9 5950X, 32 threads, 48 GiB RAM.
- Linux, Python 3.12. The server uses the Python environment from
  `/home/server/Escritorio/AI/sglang-main/.venv` in this machine; set `PYTHON`
  to any env with `tokenizers`, `jinja2`, `numpy`, `Pillow`, `requests`,
  `psutil`.
- Disk: ~50 GB for IQ4_XS model + trunk/pack; Q4_K_XL adds ~77 GB.

### 1. Build Strata `qwen4-opt`

```bash
git clone --branch qwen4-opt https://github.com/alesha-pro/Strata.git
cd Strata
git checkout 3c7556d
export PATH="/home/server/Escritorio/AI/sglang-main/.venv/bin:$PATH"   # ninja
cmake -S engine -B build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_ENABLE_CUDA=ON \
  -DSTRATA_GEOMETRY=q4_lite \
  -DCMAKE_CUDA_ARCHITECTURES=120 \
  -DCUDAToolkit_ROOT=/usr/local/cuda \
  -DCMAKE_CUDA_COMPILER=/usr/local/cuda/bin/nvcc \
  -DSTRATA_BUILD_TESTS=OFF
cmake --build build --target strata -j32

cmake -S terminal/tools/vision -B build-vision-cuda -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_VISION_CUDA=ON \
  -DCMAKE_CUDA_ARCHITECTURES=120 \
  -DCUDAToolkit_ROOT=/usr/local/cuda \
  -DCMAKE_CUDA_COMPILER=/usr/local/cuda/bin/nvcc
cmake --build build-vision-cuda --target strata-vision -j16
```

`q4_lite` is required: it is the 40-layer / 2048-hidden / 256-expert geometry.
The default `flash_next` geometry rejects this GGUF.

### 2. Download the model

```bash
export MODEL_ROOT=/home/server/models/qwen4-gguf
hf download unsloth/Qwen4-35B-A3B-GGUF \
  --include "UD-IQ4_XS/*" --include "MTP/*" --include "mmproj-F16.gguf" \
  --local-dir "$MODEL_ROOT"
```

| File | Bytes | SHA256 |
|---|---:|---|
| `UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | 20,516,282,464 | `513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c` |
| `UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | 11,520,258,240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` | 2,006,805,984 | `397b01d27efe1fc0f3f53bafb33f9d4f065cb1c22d7e4b5d042823e03b571f89` |
| `mmproj-F16.gguf` | 899,283,200 | `3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6` |

### 3. Prepare trunk, pack, MTP and profile

```bash
export MODEL_ROOT=/home/server/models/qwen4-gguf
export STRATA_ROOT=/home/server/models/Strata
export PYTHON=/home/server/Escritorio/AI/sglang-main/.venv/bin/python
QUANT=IQ4 ./scripts/prepare.sh
```

This writes `trunk40`, `pack-trunk40` (experts + dense + tokenizer), the MTP
Q4_0 runtime with the 40,525-token English draft vocab, and the 40×256 expert
profile. `QUANT=Q4` prepares the optional Q4_K_XL; `QUANT=all` prepares both.

### 4. Run

```bash
./run.sh doctor 512k       # check paths, no GPU
./run.sh serve 512k        # foreground, 0.0.0.0:7860
# or
./run.sh start 512k        # background + health wait
./run.sh stop
```

Profiles:

| Command | Context | Model | Notes |
|---|---:|---|---|
| `./run.sh serve 512k` | 524,288 | IQ4_XS | **default / best recipe** |
| `./run.sh serve 256k` | 262,144 | IQ4_XS | lower VRAM, no YaRN |
| `./run.sh serve 256k-q4kxl` | 262,144 | Q4_K_XL | optional quality test |
| `./run.sh serve official-q4-256k` | 262,144 | Q4_K_XL | official 0.2.26 |
| `./run.sh serve official-q4-256k-loop` | 262,144 | Q4_K_XL + Loop | official 0.2.26 |
| `./run.sh serve official-iq4-256k` | 262,144 | IQ4_XS | official 0.2.26 |
| `./run.sh serve official-iq4-256k-loop` | 262,144 | IQ4_XS + Loop | official 0.2.26 |
| `./run.sh serve official-q4-512k` | 524,288 | Q4_K_XL | official, 1M-native |
| `./run.sh serve official-iq4-512k` | 524,288 | IQ4_XS | official, 1M-native |
| `./run.sh serve official-q4-1m` | 1,048,576 | Q4_K_XL | official, VRAM edge |
| `./run.sh serve official-iq4-1m` | 1,048,576 | IQ4_XS | official, 24.3 GB |

Config files in `configs/` are templates with `@MODEL_ROOT@`,
`@STRATA_ROOT@`, `@OFFICIAL_ROOT@` and `@REPO_ROOT@`. `run.sh` renders them to
`.runtime/` with your environment paths; edit the template only if you change
the recipe.

### 5. Reproduce the measurements

```bash
./run.sh bench 512k        # 2K/8K/32K/64K, starts and stops the server
./run.sh quality 512k      # GSM8K 100 + vision/tools/reasoning smoke
./run.sh longctx 512k      # ~505K needle retrieval
./scripts/compare-official-long.sh  # official 512K/1M, all four profiles
```

The scripts write new receipts under `results/runs/`; the frozen receipts used
in this README are under `results/512k/`, `results/256k/`,
`results/q4kxl-256k/` and `results/official/`.

> **No API key is configured.** Anyone who can reach port 7860 can use the
> model. Add `"api_key"` to a config or `--api-key` before exposing it.

---

# IQ3_XXS + llama.cpp 1M:
LLAMA_ROOT=/home/server/models/llama.cpp-b13026 ./scripts/llama_iq3xxs_server.sh 1m

## Repository layout

```text
.
├── README.md / README.es.md      # English / Spanish
├── assets/benchmark-card.png
├── configs/
│   ├── server-512k.json          # best recipe template
│   ├── server-256k.json
│   ├── server-256k-q4kxl.json
│   ├── official-0.2.29/          # current daily driver (official 0.1.77)
│   └── official-0.2.26/          # comparisons with official 0.1.74
├── data/gsm8k_test.jsonl         # same 100-question protocol
├── docs/                         # EN/ES deep dives and comparisons
├── results/                      # raw JSON receipts, frozen
├── scripts/                      # bench, GSM8K, smoke, longctx, prep
├── systemd/qwen4-35b-5090.service
├── run.sh / stop.sh
└── patches/README.md             # no patches; pinned commit
```

## Results receipts

| Folder | Contents |
|---|---|
| `results/strata-0.2.29-0177/` | **current** official 0.1.77: 512K IQ4_XS + new MTP, GSM8K 99/100, GSQ-RCO, DFlash2 |
| `results/512k/` | 2K/8K/32K/64K, GSM8K, 505K needle, engine log (custom 0.1.73) |
| `results/256k/` | 256K IQ4_XS baseline |
| `results/q4kxl-256k/` | 256K Q4_K_XL comparison |
| `results/official/compare-official-256k/` | official 0.2.26, four profiles |
| `results/official/verify-256k/` | 3× GSM8K for IQ4/Q4 without Loop |
| `results/official-long/` | official 512K/1M: bench, GSM8K, 505K/1M needle |
| `results/llama-iq3xxs-256k/` | IQ3_XXS + llama.cpp, 256K KV q8_0 GPU |
| `results/llama-iq3xxs-1m-q4kv/` | IQ3_XXS + llama.cpp, 1M KV q4_0 GPU, needles |
| `results/llama-iq3xxs-1m-q8kv/` | IQ3_XXS + llama.cpp, 1M KV q8_0 GPU |
| `results/llama-iq3xxs-1m-kvram/` | KV-in-RAM experiment, 1.7 tok/s |
| `results/sglang/` | historical SGLang DFlash2/MTP/tuning receipts |

`results/README.md` has the complete file map.

## Caveats

- This is a **single-user** recipe. Batch slots exist but aggregate throughput
  stays ~122 tok/s; do not use it for four agents.
- Official 0.1.77 512K uses **28.1 GB** and leaves ~4.2 GB with vision
  unloaded; the custom 0.1.73 with vision uses 29.5 GB and leaves ~3 GB. Close
  other GPU programs.
- The 5090 is the target. Other cards need different `--expert-cache`,
  `CMAKE_CUDA_ARCHITECTURES`, and likely a smaller context.
- IQ4_XS is a 4-bit quant; Q4_K_XL is a higher-quality fallback, not a free
  upgrade. The 0.1.77 IQ4_XS now scores **99/100** in the same 4-bit
  footprint; the old +1 question for +4 GB comparison was the 0.2.26 engine.
- `--compat-bf16` is required for Unsloth's small Q8_0 projections; experts and
  PLE remain untouched.
- The model license and the Strata MIT license are separate; see
  [NOTICE.md](NOTICE.md).

## Local preview

```bash
python3 scripts/build_site.py
python3 -m http.server 7860 --bind 0.0.0.0
```

`index.html` is the rendered README; `README.es.html` is the Spanish version.
Links to the other Markdown files are rewritten to their generated `.html`
pages.

## Credits

- Qwen4-35B-A3B by Qwen; GGUF by Unsloth.
- Strata by Niko1221 and contributors; `qwen4-opt` branch by alesha-pro.
- Vision reader and server by the Strata project.
- Measurements, recipes and mistakes: this repo's `results/` receipts.
