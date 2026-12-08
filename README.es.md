# Receta Qwen4-35B-A3B Single-5090 (RTX 5090 32 GB, SM120)

![Tarjeta de benchmark Qwen4-35B-A3B Single-5090](assets/benchmark-card.png)

Receta de serving para **`Qwen/Qwen4-35B-A3B`** en una sola **NVIDIA RTX 5090
de 32 GB** (`sm_120`): **512K de contexto**, **visión GPU**, **tool calling**,
**MTP** y el mayor decode single-stream que medimos.

- **Modelo:** [`unsloth/Qwen4-35B-A3B-GGUF`](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) `UD-IQ4_XS` (32,0 GB: shard 1 + PLE shard 2), `MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` y `mmproj-F16.gguf`.
- **Motor:** [`alesha-pro/Strata`](https://github.com/alesha-pro/Strata), rama `qwen4-opt`, commit `3c7556d`, engine **0.1.73**, geometría `q4_lite`, CUDA 13.2, `sm_120`.
- **Contexto y memoria:** **524.288 tokens** con KV int8 y **YaRN ×2**; 10.240/10.240 expertos en VRAM; PLE en RAM; encoder de visión GPU elástico.
- **Verificado:** needle exacto a **505.452 tokens**; **GSM8K 100: 98/100**; visión (`42` → `42`), tools en paralelo y reasoning off/low/high.
- **Single-stream:** **452–478 tok/s de decode**, **0,43 s TTFT a 2K**, **8,24 s a 64K**.
- **1M oficial validado:** needle exacto a **999.923 tokens** con el motor oficial 0.2.26 (Q4_K_XL 431 s, IQ4_XS 422 s; prefill ~2,3k tok/s, TTFT ~7 min); el custom 512K sigue siendo el diario más rápido.
- **IQ3_XXS GSQ-RCO + llama.cpp:** 1M exacto con **24,6 GB VRAM**, prefill cold **3.003 tok/s**, TTFT 333,7 s, GSM8K 98/100; solo texto y decode más lento.

**English:** [README.md](README.md)

> **Actualización 8/12/2026 — Strata oficial 0.2.29 / motor 0.1.77:** el nuevo
> motor oficial de Qwen4 es ahora el diario para contexto largo. Con IQ4_XS,
> 512K, el MTP nuevo de Qwen y `--prefill 4096` hace **13.381 tok/s de prefill a
> 64K** (custom 0.1.73: 7.733), **397 tok/s de decode a 64K** (custom: 442) y
> **GSM8K 99/100**. También probamos DFlash2 y GSQ-RCO IQ3_S; ninguno supera a
> este perfil. Datos completos:
> [docs/OFFICIAL-0.2.29.es.md](docs/OFFICIAL-0.2.29.es.md) /
> [en](docs/OFFICIAL-0.2.29.en.md).
>
> La tabla de abajo es el perfil **custom 0.1.73**, conservado como fallback de
> decode a contexto corto.

---

## Resultados principales (RTX 5090 32 GB)

Todos los números tienen su JSON crudo en [`results/`](results/). Bench: una
petición cada vez, 256 tokens de salida, `reasoning_effort=off`.

| Prueba | TTFT | Decode tok/s | E2E tok/s |
|---|---:|---:|---:|
| 2K in / 256 out, c=1 | 0,431 s | **452,4** | 256,3 |
| 8K in / 256 out, c=1 | 1,138 s | **477,5** | 152,0 |
| 32K in / 256 out, c=1 | 4,207 s | **451,1** | 49,9 |
| 64K in / 256 out, c=1 | 8,241 s | **442,3** | 28,1 |

- **VRAM:** 27.861 MiB en reposo (visión descargada) / **29.474 MiB con visión**.
- **Prefill:** 6,7–7,8k tok/s (6.709 tok/s a 505K; 7.781 tok/s a 64K).
- **Prompt de 64K:** 63.725 tokens reales; ningún bench pasa de 64K.
- **Contexto largo:** needle de 505.452 tokens, **exacto**, **75,7 s** TTFT (6.709 tok/s de prefill).
- **Calidad:** GSM8K 100, seed 42, greedy, reasoning high: **98/100**, 0 fallos de parseo.
- **Funciones:** visión GPU 951 MiB (elástica), tools en paralelo, niveles de reasoning.
- **El batch no es el objetivo:** 2×131K / 4×64K se quedan en **~122 tok/s agregados**; para 4 agentes concurrentes SGLang DFlash2 (447–460 tok/s) es muy superior.

### Perfil 256K (menos VRAM / más margen)

El mismo modelo con ventana de 262.144 tokens, sin YaRN, visión GPU, prefill 1024:

| Prueba | TTFT | Decode tok/s | E2E tok/s |
|---|---:|---:|---:|
| 2K | 0,430 s | 408,1 | 244,1 |
| 8K | 1,284 s | 428,2 | 137,6 |
| 32K | 4,641 s | 452,8 | 49,2 |
| 64K | 8,843 s | 423,9 | 27,2 |

VRAM **24.531 MiB**; GSM8K **98/100**. Úsalo si compartes la 5090 con otras
tareas o quieres más VRAM libre.

---

## Por qué esta es la mejor receta en una 5090

### Los 512K son reales, no solo una configuración

El modelo fue entrenado a 262.144 tokens. El perfil 512K usa
`--rope-scaling yarn --rope-scale 2`; un código secreto enterrado al principio
de un prompt de **505.452 tokens** se recuperó exacto en **75,7 s**. Sin YaRN
el engine avisa de que las posiciones por encima de 262K usan ángulos no
entrenados.

### IQ4_XS es mejor que Q4_K_XL para el día a día

También montamos y probamos **UD-Q4_K_XL** (mismo engine, mismo 256K, visión GPU):

| 256K, engine custom | IQ4_XS | Q4_K_XL |
|---|---:|---:|
| GSM8K 100 | **98/100** | **98/100** |
| Decode 32K | **452,8 tok/s** | 443,9 tok/s |
| Decode 64K | **423,9 tok/s** | 403,4 tok/s |
| VRAM | **24.531 MiB** | 28.607 MiB |

Q4_K_XL cuesta **+4 GB** y no mejora GSM8K con el engine custom 0.1.73. Queda
solo como perfil opcional. Datos completos:
[docs/VARIANTS.es.md](docs/VARIANTS.es.md) /
[en](docs/VARIANTS.en.md).

### Probamos Strata oficial 0.2.26, pero no es el diario

El engine oficial 0.1.74 (release 0.2.26) soporta ambos quants y añade el
**Loop**. A 256K:

| Oficial 0.2.26 | IQ4_XS | Q4_K_XL |
|---|---:|---:|
| GSM8K 100 (3 pasadas) | 98/100 (3/3) | **99/100** (3/3) |
| Decode 2K | 375,7 tok/s | **399,4** |
| Decode 32K | 383,5 | **401,6** |
| Decode 64K | **357,4** | 339,1 |
| VRAM | **25.807 MiB** | 29.883 MiB |

Q4_K_XL gana **una pregunta** (arregla #47; ambos fallan #42), pero usa +4 GB y
el engine oficial es **8–16% más lento** que nuestro build custom 0.1.73 en
single-stream. **Loop** (dos pasadas de razonamiento) dio **98/100** en ambos
quants y tardó **171–188 s** frente a **68–71 s**: no mejora GSM8K y no
compensa.

También validamos **512K y 1M** en el motor oficial (sin YaRN; 1M nativo,
`--kv-resident 20480`):

| Perfil oficial | GSM8K | Needle | Decode 64K | VRAM |
|---|---:|---|---:|---:|
| `q4-512k` | **99/100** | 505.372 tok / 145,9 s | 198,5* | 31.132 MiB |
| `iq4-512k` | 98/100 | 505.372 tok / 147,6 s | 333,1 | 27.054 MiB |
| `q4-1m` | **99/100** | **999.923 tok / 431,0 s** | 336,8 | **31.932 MiB** |
| `iq4-1m` | 98/100 | **999.923 tok / 421,7 s** | 319,0 | 24.317 MiB |

\*Q4 512K a 64K es un outlier de presión de memoria. **1M funciona exacto**,
pero Q4 está al límite de VRAM y el motor oficial tarda ~146 s para 505K frente
a 75,7 s del custom 512K. A 1M: Q4 prefill **2.324,5 tok/s**, TTFT **430,2 s**,
decode 161,1 tok/s en el needle de 11 tokens; IQ4 prefill **2.375,4 tok/s**,
TTFT **421,0 s**, decode 174,9 tok/s. Las columnas de 64K son decode sostenido
de 256 tokens. Datos completos:
[docs/OFFICIAL-0.2.26.es.md](docs/OFFICIAL-0.2.26.es.md) /
[en](docs/OFFICIAL-0.2.26.en.md) ·
[OFFICIAL-LONG.es.md](docs/OFFICIAL-LONG.es.md) /
[en](docs/OFFICIAL-LONG.en.md).

### IQ3_XXS GSQ-RCO + llama.cpp: 1M con 24,6 GB

También probamos el **IQ3_XXS GSQ-RCO** de ISTA-DASLab con llama.cpp
**b13026** (soporte Qwen4), tabla ngram Q8_0, KV **q4_0 en GPU** y 1M:

| Prueba | IQ3_XXS + llama.cpp |
|---|---:|
| Decode 2K / 8K / 32K / 64K | 184,6 / 179,0 / 161,8 / **141,0 tok/s** |
| TTFT 64K | 11,60 s |
| Needle 505K cold | 505.372 tok, 126,5 s, **4.013,8 tok/s** prefill |
| Needle 1M cold | **999.924 tok, 333,7 s, 3.002,9 tok/s** prefill |
| Decode 1M (muestra 11 tok) | **32,0 tok/s** |
| VRAM a 1M | **24.567 MiB** |
| GSM8K 100 | **98/100** |

Es el **prefill 1M más rápido** que medimos y deja ~8 GB de VRAM, pero el
decode es mucho más lento que Strata (141 tok/s a 64K, 32 tok/s en el needle
1M), es solo texto y no es compatible con Strata. KV en RAM es inusable
(1,7 tok/s). KV q8_0 a 1M también entra (30,97 GB) pero no mejora (335,8 s /
31,8 tok/s vs 333,7 s / 32,0); usa q4_0. Datos completos:
[docs/LLAMA-CPP-IQ3_XXS.es.md](docs/LLAMA-CPP-IQ3_XXS.es.md) /
[en](docs/LLAMA-CPP-IQ3_XXS.en.md).

### SGLang sigue siendo el rey de la concurrencia

SGLang DFlash2 mantiene 447–460 tok/s con 4 peticiones reales a 31K–52K de
contexto. El single-stream de Strata es mucho más rápido y su contexto es mucho
mayor, pero su scheduler no escala con este modelo. Elige **Strata 512K** para
un usuario / contexto máximo, **SGLang** para cuatro agentes. Datos completos:
[docs/SGLANG-VS-STRATA.es.md](docs/SGLANG-VS-STRATA.es.md) /
[en](docs/SGLANG-VS-STRATA.en.md).

---

## Arranque rápido

### Hardware / software usado

- NVIDIA RTX 5090 32.607 MiB, driver 595.99.02, CUDA 13.2, SM120.
- AMD Ryzen 9 5950X, 32 hilos, 48 GiB RAM.
- Linux, Python 3.12. El server usa el entorno de
  `/home/server/Escritorio/AI/sglang-main/.venv` en esta máquina; pon `PYTHON`
  a cualquier entorno con `tokenizers`, `jinja2`, `numpy`, `Pillow`, `requests`,
  `psutil`.
- Disco: ~50 GB para IQ4_XS + trunk/pack; Q4_K_XL añade ~77 GB.

### 1. Compilar Strata `qwen4-opt`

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

`q4_lite` es obligatorio: es la geometría de 40 capas / 2048 hidden / 256
expertos. La geometría por defecto `flash_next` rechaza este GGUF.

### 2. Descargar el modelo

```bash
export MODEL_ROOT=/home/server/models/qwen4-gguf
hf download unsloth/Qwen4-35B-A3B-GGUF \
  --include "UD-IQ4_XS/*" --include "MTP/*" --include "mmproj-F16.gguf" \
  --local-dir "$MODEL_ROOT"
```

| Fichero | Bytes | SHA256 |
|---|---:|---|
| `UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | 20.516.282.464 | `513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c` |
| `UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | 11.520.258.240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf` | 2.006.805.984 | `397b01d27efe1fc0f3f53bafb33f9d4f065cb1c22d7e4b5d042823e03b571f89` |
| `mmproj-F16.gguf` | 899.283.200 | `3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6` |

### 3. Preparar trunk, pack, MTP y perfil

```bash
export MODEL_ROOT=/home/server/models/qwen4-gguf
export STRATA_ROOT=/home/server/models/Strata
export PYTHON=/home/server/Escritorio/AI/sglang-main/.venv/bin/python
QUANT=IQ4 ./scripts/prepare.sh
```

Esto escribe `trunk40`, `pack-trunk40` (expertos + dense + tokenizer), el
runtime MTP Q4_0 con el draft vocab inglés de 40.525 tokens y el perfil 40×256.
`QUANT=Q4` prepara el Q4_K_XL opcional; `QUANT=all` prepara ambos.

### 4. Arrancar

```bash
./run.sh doctor 512k       # comprueba rutas, sin GPU
./run.sh serve 512k        # primer plano, 0.0.0.0:7860
# o
./run.sh start 512k        # segundo plano + espera de health
./run.sh stop
```

Perfiles:

| Comando | Contexto | Modelo | Nota |
|---|---:|---|---|
| `./run.sh serve 512k` | 524.288 | IQ4_XS | **por defecto / mejor receta** |
| `./run.sh serve 256k` | 262.144 | IQ4_XS | menos VRAM, sin YaRN |
| `./run.sh serve 256k-q4kxl` | 262.144 | Q4_K_XL | prueba de calidad opcional |
| `./run.sh serve official-q4-256k` | 262.144 | Q4_K_XL | oficial 0.2.26 |
| `./run.sh serve official-q4-256k-loop` | 262.144 | Q4_K_XL + Loop | oficial 0.2.26 |
| `./run.sh serve official-iq4-256k` | 262.144 | IQ4_XS | oficial 0.2.26 |
| `./run.sh serve official-iq4-256k-loop` | 262.144 | IQ4_XS + Loop | oficial 0.2.26 |
| `./run.sh serve official-q4-512k` | 524.288 | Q4_K_XL | oficial, 1M nativo |
| `./run.sh serve official-iq4-512k` | 524.288 | IQ4_XS | oficial, 1M nativo |
| `./run.sh serve official-q4-1m` | 1.048.576 | Q4_K_XL | oficial, límite VRAM |
| `./run.sh serve official-iq4-1m` | 1.048.576 | IQ4_XS | oficial, 24,3 GB |

Los ficheros de `configs/` son plantillas con `@MODEL_ROOT@`,
`@STRATA_ROOT@`, `@OFFICIAL_ROOT@` y `@REPO_ROOT@`. `run.sh` los renderiza en
`.runtime/` con tus rutas; edita la plantilla solo si cambias la receta.

### 5. Reproducir las mediciones

```bash
./run.sh bench 512k        # 2K/8K/32K/64K, arranca y para el server
./run.sh quality 512k      # GSM8K 100 + smoke de visión/tools/reasoning
./run.sh longctx 512k      # needle de ~505K
./scripts/compare-official-long.sh  # oficial 512K/1M, cuatro perfiles
```

Los scripts escriben recibos nuevos en `results/runs/`; los recibos congelados
de este README están en `results/512k/`, `results/256k/`,
`results/q4kxl-256k/` y `results/official/`.

> **No hay API key configurada.** Cualquiera que alcance el puerto 7860 puede
> usar el modelo. Añade `"api_key"` a un config o `--api-key` antes de exponerlo.

---

## Estructura del repo

```text
.
├── README.md / README.es.md      # inglés / español
├── assets/benchmark-card.png
├── configs/
│   ├── server-512k.json          # plantilla de la mejor receta
│   ├── server-256k.json
│   ├── server-256k-q4kxl.json
│   ├── official-0.2.29/          # diario actual (oficial 0.1.77)
│   └── official-0.2.26/          # comparaciones con el oficial 0.1.74
├── data/gsm8k_test.jsonl         # mismas 100 preguntas
├── docs/                         # comparativas y detalles EN/ES
├── results/                      # JSON crudos, congelados
├── scripts/                      # bench, GSM8K, smoke, longctx, prep
├── systemd/qwen4-35b-5090.service
├── run.sh / stop.sh
└── patches/README.md             # sin parches; commit fijado
```

## Recibos de resultados

| Carpeta | Contenido |
|---|---|
| `results/strata-0.2.29-0177/` | **actual** oficial 0.1.77: 512K IQ4_XS + MTP nuevo, GSM8K 99/100, GSQ-RCO, DFlash2 |
| `results/512k/` | 2K/8K/32K/64K, GSM8K, needle 505K, log del engine (custom 0.1.73) |
| `results/256k/` | baseline IQ4_XS a 256K |
| `results/q4kxl-256k/` | comparación Q4_K_XL a 256K |
| `results/official/compare-official-256k/` | oficial 0.2.26, cuatro perfiles |
| `results/official/verify-256k/` | 3× GSM8K de IQ4/Q4 sin Loop |
| `results/official-long/` | oficial 512K/1M: bench, GSM8K, needle 505K/1M |
| `results/llama-iq3xxs-256k/` | IQ3_XXS + llama.cpp, 256K KV q8_0 GPU |
| `results/llama-iq3xxs-1m-q4kv/` | IQ3_XXS + llama.cpp, 1M KV q4_0 GPU, needles |
| `results/llama-iq3xxs-1m-q8kv/` | IQ3_XXS + llama.cpp, 1M KV q8_0 GPU |
| `results/llama-iq3xxs-1m-kvram/` | experimento KV en RAM, 1,7 tok/s |
| `results/sglang/` | recibos históricos de SGLang DFlash2/MTP/tuning |

`results/README.md` tiene el mapa completo de ficheros.

## Limitaciones

- Es una receta **single-user**. Los slots de batch existen, pero el agregado
  se queda en ~122 tok/s; no la uses para cuatro agentes.
- El oficial 0.1.77 a 512K usa **28,1 GB** y deja ~4,2 GB con visión descargada;
  el custom 0.1.73 con visión usa 29,5 GB y deja ~3 GB. Cierra otros programas
  de GPU.
- La 5090 es el objetivo. Otras tarjetas necesitan otro `--expert-cache`,
  `CMAKE_CUDA_ARCHITECTURES` y probablemente menos contexto.
- IQ4_XS es un quant de 4 bits; Q4_K_XL es un fallback de más calidad, no una
  mejora gratis. El IQ4_XS de 0.1.77 ahora saca **99/100** con el mismo
  footprint de 4 bits; la comparación de +1 pregunta por +4 GB era el motor
  0.2.26.
- `--compat-bf16` es necesario para las proyecciones Q8_0 pequeñas de Unsloth;
  expertos y PLE quedan intactos.
- La licencia del modelo y la MIT de Strata son separadas; ver
  [NOTICE.md](NOTICE.md).

## Vista local

```bash
python3 scripts/build_site.py
python3 -m http.server 7860 --bind 0.0.0.0
```

`index.html` es el README renderizado; `README.es.html` es la versión española.
Los enlaces a los demás Markdown se reescriben a sus páginas `.html`.

## Créditos

- Qwen4-35B-A3B de Qwen; GGUF de Unsloth.
- Strata de Niko1221 y contribuidores; rama `qwen4-opt` de alesha-pro.
- Vision reader y server del proyecto Strata.
- Mediciones, recetas y errores: los recibos de `results/` de este repo.
