# Strata oficial 0.2.26: validación 512K y 1M

Motor oficial `strata` 0.1.74, **sin YaRN** (el GGUF es nativo 1M),
`--kv-resident 20480`, KV int8, prefill 1024, MTP, visión GPU y tools.
RTX 5090 32 GB, **2026-12-06**.

## Resultados

| Perfil | GSM8K | Needle | 2K TTFT / decode | 8K | 32K | 64K | VRAM pico |
|---|---:|---|---:|---:|---:|---:|---:|
| `official-q4-512k` | **99/100** | 505.372 tok, 145,9 s | 0,499 s / 370,0 | 1,545 / 372,3 | 5,787 / 372,1 | 17,194 / **198,5** | 31.132 MiB |
| `official-iq4-512k` | **98/100** | 505.372 tok, 147,6 s | 0,507 / 359,7 | 1,542 / 395,0 | 5,659 / 371,9 | 11,683 / 333,1 | 27.054 MiB |
| `official-q4-1m` | **99/100** | **999.923 tok, 431,0 s** | 0,617 / 365,8 | 1,852 / 329,8 | 6,742 / 349,9 | 13,633 / 336,8 | **31.932 MiB** |
| `official-iq4-1m` | **98/100** | **999.923 tok, 421,7 s** | 0,593 / 353,7 | 1,738 / 362,4 | 6,385 / 357,2 | 13,217 / 319,0 | 24.317 MiB |

Decode en tok/s; TTFT en segundos. Bench de 3 prompts y 256 tokens,
`reasoning_effort=off`. Calidad: mismas 100 preguntas GSM8K, seed 42, greedy,
reasoning high. Visión (`42` → `42`), tools en paralelo y reasoning
off/low/high pasaron en los cuatro perfiles.

### Velocidad a 1M

| Perfil | Prefill | TTFT / primera respuesta | Decode (needle de 11 tokens) | Decode a 64K (256 tok) |
|---|---:|---:|---:|---:|
| `q4-1m` | **2.324,5 tok/s** | **430,2 s** (7m10s) | 161,1 tok/s | 336,8 tok/s |
| `iq4-1m` | **2.375,4 tok/s** | **421,0 s** (7m01s) | 174,9 tok/s | 319,0 tok/s |

El decode a 1M es una muestra corta de 11 tokens; la columna de 64K es el bench
sostenido de 256 tokens. Ambos prompts de 1M fueron 999.924 tokens reales y
devolvieron el código exacto. La petición completa tardó 431,0 s (Q4) /
421,7 s (IQ4).

## Lectura

- **1M es real.** Ambos quants recuperaron un código enterrado al principio de
  un prompt de **999.923 tokens**. Q4 tardó 431,0 s; IQ4 421,7 s.
- **Q4_K_XL gana +1 en GSM8K** (99 vs 98), igual que a 256K. Arregla #47; ambos
  fallan #42.
- **Q4_K_XL 1M está al límite de VRAM:** 31.932 MiB de pico en una tarjeta de
  32.607 MiB. El smoke de visión pasó, pero cualquier otro proceso de GPU lo
  rompería.
- **IQ4_XS 1M es el perfil 1M seguro:** 24.317 MiB, 98/100.
- **El motor oficial es lento frente al custom 0.1.73:** el custom 512K
  recuperó 505K en **75,7 s**; el oficial 512K tarda **~146 s** y 1M
  **~422–431 s**. Prefill oficial ~2,3–3,5k tok/s frente a ~6,7k custom.
- La celda Q4 512K 64K (**198,5 tok/s**, 31,1 GiB) es un outlier compatible
  con presión de memoria; IQ4 512K a 64K da 333,1 tok/s. Q4 1M a 64K da
  336,8 tok/s.

## Recomendación

- **Diario:** custom 0.1.73 + IQ4_XS 512K (más rápido, 6,4 GB de margen).
- **Perfil 1M de calidad:** oficial Q4_K_XL 1M (99/100) si la 5090 está libre;
  si no, oficial IQ4_XS 1M (98/100, 24,3 GB).
- **No usar el 1M oficial como servidor concurrente:** Q4 ya está a 31,9 GB y
  esta receta es single-user.
- **No hace falta YaRN** en el motor oficial: el GGUF es nativo 1M.

## Reproducir

```bash
cd /home/server/models/qwen4-35b-a3b-single-5090
./scripts/compare-official-long.sh
```

Recibos: `results/official-long/<profile>/` (bench, GSM8K, needle).
