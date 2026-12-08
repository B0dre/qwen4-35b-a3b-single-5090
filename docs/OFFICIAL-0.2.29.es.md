# Qwen4-35B-A3B en Strata oficial 0.2.29 (motor 0.1.77): 512K, MTP nuevo, DFlash2 y GSQ-RCO

Medido en una **RTX 5090 de 32 GB** (`sm_120`, 575 W), el **8/12/2026**, con
**Strata oficial 0.2.29 / motor 0.1.77** (paquete CUDA 13.0), Qwen4-35B-A3B
`UD-IQ4_XS`, contexto 512K, KV int8, visión GPU, tools y el **MTP nuevo de
Qwen** del 7/12/2026.

Es la continuación de [OFFICIAL-0.2.26.es.md](OFFICIAL-0.2.26.es.md) y de la
receta custom `qwen4-opt` 0.1.73 del README principal.

## Qué cambia en 0.2.29

- Motor **0.1.77** para NVIDIA (Linux/Windows), release **0.2.29**.
- **MTP nuevo de Qwen** (7/12/2026): el release promete +6–13 % de decode con
  respuestas idénticas.
- **DFlash2** pasa a ser un drafter opt-in para Qwen4 (checkpoint de RadixArk,
  `--draft-tap block-input`), no el default.
- **GSQ-RCO** (IQ2_S, IQ3_XXS, IQ3_S) ya lo soporta el motor.
- El stack CUDA de Qwen4 fusionado (PR #8211) trae mucho más prefill: el
  release/PR habla de hasta ~19,3k tok/s a 32K y hasta ~2,19k tok/s en edición
  JSON Wide-64 en una 5090. Son picos de cargas concretas, no decode normal de
  chat.

## Perfil final 512K

| Elemento | Valor |
|---|---|
| Modelo | `UD-IQ4_XS` trunk40 + shard 2 (PLE) |
| Motor | `strata` oficial **0.1.77** |
| Contexto / KV | **524.288** / `int8` |
| Chunk de prefill | **4096** |
| MTP | MTP nuevo de Qwen, Q8_0 nativo, **vocab inglés de 40.525 tokens**, `--spec 4 --spec-min-p 0.5` |
| Visión | `strata-vision`, GPU elástica |
| VRAM | **28.129 MiB** (4,2 GB libres, visión descargada) |
| Calidad | **GSM8K 100: 99/100** (solo falla #42; 0 fallos de parseo) |
| API id | `qwen4-35b-a3b-ud-iq4_xs`; el servidor también acepta `qwen4` |

El runtime MTP se construye desde
`MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` (SHA-256 `09ee7b…`, el fichero del 7/12) con
`tools/qwen4_mtp_rt.py --experts native`.

## Velocidad a 512K

Una petición a la vez, 256 tokens generados (salvo donde se indica),
temperatura 0, reasoning off. El prompt es un registro sintético largo con un
código único; cada ejecución empieza en frío.

| Contexto | Tokens de prompt | TTFT | Prefill tok/s | Decode tok/s |
|---|---:|---:|---:|---:|
| 64K | 64.894 | **4,85 s** | **13.381** | **397,1** |
| 131K | 130.584 | 11,92 s | 10.958 | 364,1 |
| 256K | 261.975 | 21,98 s | **11.921** | 353,5 |
| 384K | 393.368 | 37,22 s | 10.569 | 216,3 (126 tokens) |
| 505K | 505.415 | 53,42 s | 9.461 | 124,5 |

**Needle 505K:** 505.374 tokens, **49,1 s**, 10.362 tok/s de prefill, respuesta
exacta.

La fila de 384K generó 126 tokens (el modelo paró antes); su decode no es una
muestra completa de 256. La de 505K sí es un decode sostenido de 256 tokens.

### Chunk de prefill 1024 vs 4096

El perfil viejo usaba `--prefill 1024`; el default de 0.1.77 para Qwen4 es 4096.

| Contexto | 1024: prefill / decode | 4096: prefill / decode | Ganancia prefill |
|---|---:|---:|---:|
| 64K | 9.580 / 362,6 | **13.381 / 397,1** | **+39,7 %** |
| 131K | 9.350 / 368,6 | 10.958 / 364,1 | +17,2 % |
| 256K | 8.784 / 345,1 | **11.921 / 353,5** | **+35,7 %** |
| 384K | 8.065 / 296,0 | 10.569 / 216,3 | +31,0 % |
| 505K | 7.537 / 159,2 | 9.461 / 124,5 | +25,5 % |

`4096` gana claramente en prefill y es lo que usa Control. No se usó `8192`
porque el proyecto documenta que puede cambiar respuestas largas.

### Contra el custom 0.1.73 512K

El perfil viejo custom `alesha-pro/Strata` `qwen4-opt` 0.1.73 medía:

| Contexto | Prefill 0.1.73 | Decode 0.1.73 | Prefill 0.1.77 | Decode 0.1.77 |
|---|---:|---:|---:|---:|
| 64K | 7.733 | **442,3** | **13.381** | 397,1 |
| 131K | 7.452 | 370,4* | **10.958** | 364,1 |
| 256K | 6.888 | 275,6* | **11.921** | **353,5** |
| 384K | 6.689 | 280,0* | **10.569** | 216,3 |
| 505K | 6.588 | 319,6* | **9.461** | 124,5 |

\*Los decode de 131K–505K del 0.1.73 se midieron con solo **7 tokens
generados**; son muestras cortas, no decode sostenido. Las filas de 0.1.77 son
de 256 tokens. La de 64K es el único A/B limpio de 256 tokens: **0.1.73 sigue
ganando decode a contexto corto** (442 vs 397), mientras **0.1.77 gana prefill
por un 73 %**.

A 505K el needle del oficial 0.2.26 IQ4_XS tardaba **147,6 s**; el 0.1.77 tarda
**49,1 s** (~3× más rápido). Esa es la mejora real para prompts largos.

## DFlash2 (opt-in) — aquí no mejora

El pack DFlash2 de Qwen4 (RadixArk, Q4_0 + selector Q4_0) se descargó y empaquetó
con la herramienta oficial (213 MB). A 64K, prompt de texto:

| Drafter | Prefill | Decode | Drafts aceptados |
|---|---:|---:|---:|
| MTP, spec 4 | 9.580 | **362,6** | 120 / 265 |
| DFlash2, spec 8, conf 0,5 | 9.829 | 339,3 | 103 / 214 |
| DFlash2, spec 8, conf 0,35 | 9.722 | 327,2 | 113 / 269 |
| DFlash2, código corto, caliente | — | 444–463 | 156 / 304 |

DFlash2 es **más lento que MTP en texto libre** y solo empata en código corto.
MTP sigue siendo el default. Los titulares de 2.000 tok/s son ediciones JSON
Wide-64 con lookup de prompt, no chat normal.

## GSQ-RCO IQ3_S (16,6 GB) — menos VRAM, decode más lento

El motor oficial carga **GSQ-RCO IQ3_S** de ISTA-DASLab (16,6 GB) de forma
nativa, con su MTP `blk.40` dentro del fichero (Q4_K, 432 MB) y la tabla ngram
Q8_0:

| Contexto | Prefill | Decode | VRAM |
|---|---:|---:|---:|
| 64K | 11.372 (frío) / **12.428** (caliente) | 121,1 / **195,4** | **23.497 MiB** |
| 256K | 11.316 | 137,9 | 23.497 MiB |
| 505K | 9.545 | 136,6 | 23.497 MiB |

Deja **8,6 GB libres** y pasa visión/tools/reasoning, pero su decode es **~2×
más lento que IQ4_XS a 64K** y ~2,5× a 256K. Es una opción de poca VRAM, no el
daily driver.

## Calidad

- **GSM8K 100: 99/100**, solo falla la pregunta **#42**; 0 fallos de parseo,
  61,3 s de pared, 239,6 tokens de salida de media (mismas 100 preguntas, seed
  42, greedy, reasoning high, concurrencia 1).
  El custom 0.1.73 y el oficial 0.2.26 IQ4 sacaban **98/100** (#42 y #47); el
  0.1.77 arregla **#47**. La única que queda, #42, la fallan todos los perfiles.
- **Needle 505K:** exacto (`NEEDLE-505K-0177`).
- **Visión:** imagen “42” → `42`.
- **Tools:** `get_weather(Madrid)` + `get_time(Paris)` en paralelo, JSON válido.
- **Reasoning:** off / low / high correctos.

## Veredicto

- **Nuevo daily driver: oficial 0.2.29 / motor 0.1.77**, IQ4_XS, 512K, MTP,
  `--prefill 4096`. Es el upstream soportado, tiene MTP nuevo, DFlash2 y
  GSQ-RCO, su prefill es **40–73 % más rápido** que el custom 0.1.73 y GSM8K es
  **99/100** (el mejor resultado de IQ4_XS que hemos medido).
- **El custom 0.1.73 sigue siendo el rey del decode a contexto corto** (442 vs
  397 tok/s a 64K). Guárdalo como fallback si casi todo tu uso es chat a <64K y
  quieres el último 10 %.
- **DFlash2 no merece la pena para este modelo/uso**; MTP es más rápido en texto.
- **GSQ-RCO IQ3_S es una opción de poca VRAM**, no una mejora de velocidad.

## Reproducir

```bash
cd /home/server/models/strata-official-0.2.26
./run.sh iq4-512k-0177-en-p4096
# health, models, smoke:
curl -s http://127.0.0.1:7860/health
python3 /home/server/models/qwen4/smoke_full.py \
  --base-url http://127.0.0.1:7860 --model qwen4

# contexto largo + needle:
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

JSON crudo: [`../results/strata-0.2.29-0177/`](../results/strata-0.2.29-0177/).
Configs: [`../configs/official-0.2.29/`](../configs/official-0.2.29/).
