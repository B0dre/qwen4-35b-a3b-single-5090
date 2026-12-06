# llama.cpp + IQ3_XXS GSQ-RCO a 1M

Prueba de **`ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF` IQ3_XXS** con
**llama.cpp b13026** (build posterior al merge Qwen4, `4f96610ea`), solo texto.
RTX 5090 32 GB, **2026-12-06**.

## Montaje

- Modelo: `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf`, 15.537.914.144 B
  (`187f5736…`).
- Tabla n-gram: `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf`, 21.760.487.616 B
  (`537fac73…`), enlazada como `...-00002-of-00002.gguf`.
- llama.cpp b13026, runtime CUDA 13.5, `-ngl 99`, Flash Attention on.
- Contexto **1.048.576**, `--parallel 1`.
- KV: **q4_0 en GPU** (`-ctk q4_0 -ctv q4_0`) para 1M. KV q8_0 en GPU cabe a
  256K; nuestro primer intento a 1M con q8_0/slots por defecto dio OOM, así que
  1M se midió con q4_0. KV en RAM (`-nkvo`) funciona pero es inusable (abajo).
- Solo texto: sin mmproj/visión.

El 1M usa **24.567 MiB de VRAM** y deja ~8 GB libres; el 256K usa 18.719 MiB.

## Velocidad

| Contexto / KV | TTFT 2K / decode | 8K | 32K | 64K | VRAM |
|---|---:|---:|---:|---:|---:|
| 256K, KV q8_0 GPU | 0,394 s / **188,0** | 1,117 / **183,4** | 4,187 / **163,6** | 8,452 / **144,1** | 18.719 MiB |
| **1M, KV q4_0 GPU** | 0,500 / **184,6** | 1,509 / **179,0** | 5,698 / **161,8** | 11,603 / **141,0** | **24.567 MiB** |
| 1M, KV q8_0 GPU | 0,504 / **186,2** | — | — | 11,743 / **142,7** | 30.967 MiB |

Decode en tok/s; bench de 3 prompts, 256 tokens, `reasoning_effort=off`.

### Contexto largo

| Prueba | Prompt | TTFT | Prefill | Decode (respuesta de 11 tok) |
|---|---:|---:|---:|---:|
| 505K, cold | 505.372 tok | 126,5 s | **4.013,8 tok/s** | 52,8 tok/s |
| 1M, cold | 999.924 tok | **333,7 s** (5m34s) | **3.002,9 tok/s** | **32,0 tok/s** |
| 1M, 505K de prefijo cacheados | 999.924 tok | 208,6 s | 2.380,5 tok/s en 494.807 nuevos | 31,7 tok/s |
| 1M, cold, KV q8_0 | 999.924 tok | 335,8 s | 2.987,6 tok/s | 31,8 tok/s |

**KV q8_0 a 1M** entra con `--parallel 1` (30.967 MiB) pero no mejora: 335,8 s
y 31,8 tok/s frente a 333,7 s / 32,0 de q4_0, por 6,4 GB más de VRAM. Usa q4_0
para 1M.

El needle de 1M fue exacto (`TITAN-8842-ZP`). El decode de 11 tokens es una
muestra corta; el decode sostenido de 64K con 256 tokens es **141,0 tok/s**.

### KV en RAM no es viable

Con KV q8_0 en RAM (`-nkvo`) el contexto 1M es exacto pero el decode cae a
**1,7 tok/s** y el prefill a ~700 tok/s. No uses esa ruta; para 1M usa KV q4_0
en VRAM.

## Calidad

GSM8K 100, mismo protocolo, seed 42, greedy, reasoning high:

| Modelo | GSM8K | Fallos | Wall |
|---|---:|---|---:|
| IQ3_XXS + llama.cpp | **98/100** | #42, #47 | 146,7 s |
| Strata IQ4_XS 1M | 98/100 | #42, #47 | — |
| Strata Q4_K_XL 1M | **99/100** | #42 | — |

La model card reporta 99,6% del modelo base en AIME25/GPQA-D/LCB v6; en nuestro
GSM8K empata con IQ4_XS a 98/100. El recibo de las 100 preguntas está en
`results/llama-iq3xxs-1m-q4kv/gsm8k-100.json`.

## Comparativa

| | llama.cpp IQ3_XXS 1M | Strata Q4 1M | Strata IQ4 1M | Custom IQ4 512K |
|---|---:|---:|---:|---:|
| Prefill 1M | **3.003 tok/s** | 2.324 | 2.375 | — |
| TTFT 1M | **333,7 s** | 430,2 s | 421,0 s | 75,7 s @505K |
| Decode 64K | 141,0 | 336,8 | 319,0 | 442,3 |
| Decode 1M (11 tok) | 32,0 | 161,1 | 174,9 | — |
| GSM8K | 98/100 | **99/100** | 98/100 | 98/100 |
| VRAM 1M | **24.567 MiB** | 31.932 | 24.317 | 29.474 @512K |
| Visión | no | sí | sí | sí |

**Lectura:** IQ3_XXS + llama.cpp es el **prefill 1M más rápido** que medimos
(3,0k tok/s cold, 5m34s TTFT) y deja 8 GB de VRAM, pero su **decode es mucho
más lento** (32 tok/s en el needle de 1M, 141 tok/s a 64K) y es solo texto.
El Strata oficial 1M decodifica ~5× más rápido en el needle pero tarda 7 min en
prefill; el custom IQ4 512K es el rey de velocidad si 512K es suficiente.

## Reproducir

```bash
cd /home/server/models/qwen4-35b-a3b-single-5090
LLAMA_ROOT=/home/server/models/llama.cpp-b13026 \
  ./scripts/llama_iq3xxs_server.sh 1m
```

El motor está fijado a llama.cpp **b13026**; builds anteriores fallan con
`unknown pre-tokenizer type: 'qwen4'`.
