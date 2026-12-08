# Pinned versions / Versiones fijadas

- **Current daily driver / diario actual:** official **Strata 0.2.29**,
  `strata` engine **0.1.77**, CUDA 13.0, `sm_120`; Qwen4 `UD-IQ4_XS`, 512K,
  int8 KV, `--prefill 4096`, new Qwen MTP (Q8_0 native, 40,525-token English
  draft vocab, `--spec 4 --spec-min-p 0.5`), GPU vision and tools.
- **Custom fallback / fallback custom:** [`alesha-pro/Strata`](https://github.com/alesha-pro/Strata)
  branch `qwen4-opt`, commit `3c7556d`, engine **0.1.73**, geometry `q4_lite`;
  still the short-context decode king (442 vs 397 tok/s at 64K).
- **CUDA:** 13.0 for the official 0.1.77 package; 13.2 / `nvcc` 13.2 for the
  custom build; arch `sm_120`; driver 595.99.02.
- **Model:** `unsloth/Qwen4-35B-A3B-GGUF`, `UD-IQ4_XS`, shard 1 + PLE shard 2.
- **MTP:** `MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` at the **2026-12-07** revision
  (`09ee7b…`), runtime native Q8_0, English draft vocab 40,525 tokens.
- **Vision:** `mmproj-F16.gguf`, `strata-vision` built with
  `-DSTRATA_VISION_CUDA=ON`, sm_120.
- **Official comparison:** Strata 0.2.26, `strata-q4-lite` 0.1.74, CUDA 13.0,
  sm_120 (kept in `/home/server/models/strata-official-0.2.26`).
- **llama.cpp IQ3_XXS test:** llama.cpp **b13026** (`4f96610ea`, after the
  Qwen4 merge), CUDA 13.5 runtime, model IQ3_XXS + ngram Q8_0, 1M KV q4_0.
- **Python:** 3.12; the server was run with
  `/home/server/Escritorio/AI/sglang-main/.venv/bin/python`.

The pinned Strata commit is a fork branch: it contains the Qwen4 speed work
used for this 5090 recipe. Do not `git pull` over it if you want to reproduce
these exact numbers.
