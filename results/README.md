# Results / Resultados

Frozen JSON receipts used by the READMEs. Every bench uses the OpenAI streaming
endpoint, 256 output tokens and `reasoning_effort=off` unless noted. GSM8K uses
the same 100 questions (`../data/gsm8k_test.jsonl`), seed 42, greedy, reasoning
high.

Todos los números de los README salen de estos JSON. Bench: endpoint OpenAI
streaming, 256 tokens de salida y `reasoning_effort=off` salvo que se indique.
GSM8K usa las mismas 100 preguntas (`../data/gsm8k_test.jsonl`), seed 42,
greedy, reasoning high.

## Official Strata 0.2.29 / engine 0.1.77 (current daily driver / diario actual)

| Folder | Contents |
|---|---|
| `strata-0.2.29-0177/` | 512K IQ4_XS + new Qwen MTP, prefill 1024 vs 4096, GSM8K 99/100, GSQ-RCO IQ3_S, DFlash2 |
| `strata-0.2.29-0177/iq4xs-mtp-p4096/` | final profile: 64K–505K, 256-token sustained decode, 505K needle |
| `strata-0.2.29-0177/gsq-iq3s/` | GSQ-RCO IQ3_S (16.6 GB), 64K/256K/505K |
| `strata-0.2.29-0177/dflash2/` | DFlash2 64K, draft-conf 0.5 and 0.35 |

## 512K — best recipe / mejor receta (custom 0.1.73)

| File | Test |
|---|---|
| `512k/c1-2k.json` | 2K in, 3 prompts |
| `512k/c1-8k.json` | 8K in, 3 prompts |
| `512k/c1-32k.json` | 32K in, 3 prompts (r3) |
| `512k/c1-64k.json` | 64K in, 3 prompts (r3) |
| `512k/gsm8k-100.json` | GSM8K 100, 98/100 |
| `512k/longctx-505k.json` | 505,452-token needle, exact |
| `512k/engine.log` | Engine start/log with 512K + YaRN |

## 256K — custom IQ4_XS / baseline

| File | Test |
|---|---|
| `256k/c1-*.json` | 2K/8K/32K/64K |
| `256k/gsm8k-100.json` | GSM8K 100, 98/100 |

## Q4_K_XL at 256K — custom engine / motor custom

| File | Test |
|---|---|
| `q4kxl-256k/c1-*.json` | 2K/8K/32K/64K |
| `q4kxl-256k/gsm8k-100.json` | GSM8K 100, 98/100 |

## SGLang DFlash2 (historical)

`results/sglang/` keeps the old SGLang receipts (`dflash2/`, `mtp/`, `tune/`,
`quality/`) used by the concurrency comparison. The SGLang weights were deleted
after measuring; these files are historical.

## Official Strata 0.2.26

| Folder | Contents |
|---|---|
| `official/compare-official-256k/iq4-256k/` | IQ4_XS, MTP, no Loop |
| `official/compare-official-256k/iq4-256k-loop/` | IQ4_XS + Loop |
| `official/compare-official-256k/q4-256k/` | Q4_K_XL, MTP, no Loop |
| `official/compare-official-256k/q4-256k-loop/` | Q4_K_XL + Loop |
| `official/verify-256k/q4-256k/gsm8k-run{1,2,3}.json` | 99/100 × 3 |
| `official/verify-256k/iq4-256k/gsm8k-run{1,2,3}.json` | 98/100 × 3 |
| `official-long/official-q4-512k/` | 512K Q4_K_XL: bench, GSM8K, 505K needle |
| `official-long/official-iq4-512k/` | 512K IQ4_XS: bench, GSM8K, 505K needle |
| `official-long/official-q4-1m/` | 1M Q4_K_XL: bench, GSM8K, 1M needle |
| `official-long/official-iq4-1m/` | 1M IQ4_XS: bench, GSM8K, 1M needle |

## IQ3_XXS GSQ-RCO + llama.cpp

| Folder | Contents |
|---|---|
| `llama-iq3xxs-256k/` | 256K, KV q8_0 GPU, bench 2K–64K |
| `llama-iq3xxs-1m-q4kv/` | 1M, KV q4_0 GPU, bench 2K–64K, GSM8K, 505K/1M needles |
| `llama-iq3xxs-1m-q8kv/` | 1M, KV q8_0 GPU, 2K/64K and 1M needle |
| `llama-iq3xxs-1m-kvram/` | 1M with KV in RAM: 1.7 tok/s, discarded |

The 1M q4kv folder has `longctx-1m-cached.json` (505K prefix cached) and
`longctx-1m-cold.json` (cold, 333.7 s).

See [`../docs/OFFICIAL-0.2.26.en.md`](../docs/OFFICIAL-0.2.26.en.md) /
[es](../docs/OFFICIAL-0.2.26.es.md).

## New runs / ejecuciones nuevas

`../run.sh bench 512k`, `quality 512k` and `longctx 512k` write to
`results/runs/<timestamp>-<profile>/`; those are ignored by git.

`../run.sh bench 512k`, `quality 512k` y `longctx 512k` escriben en
`results/runs/<timestamp>-<profile>/`; git los ignora.
