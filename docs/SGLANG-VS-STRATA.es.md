# Qwen4-35B-A3B: SGLang DFlash2 vs Strata GGUF en RTX 5090

Comparativa medida el **2026-12-04** en la RTX 5090 de 32 GB, mismo prompt
sintético y mismos 100 problemas GSM8K. Puertos y modelos idénticos (`qwen4`,
7860).

> **Nota:** los pesos de SGLang (`Qwen4-35B-A3B-NVFP4` y `Dflash2`) se borraron
> después de medir para liberar disco. Los números son históricos; para
> reproducir SGLang habría que volver a descargar los modelos.

## Qué se comparó

| | SGLang DFlash2 32K | SGLang DFlash2 52K | Strata 512K |
|---|---|---|---|
| Modelo | NVFP4 RadixArk | NVFP4 RadixArk | GGUF UD-IQ4_XS Unsloth |
| KV | BF16 | FP8 | int8 |
| RoPE | nativo | nativo | YaRN ×2 |
| Speculative | DFlash2 block 8 | DFlash2 block 8 | MTP Q4_0 + draft vocab 40.525 |
| Contexto | 31.680 | 52.352 | **524.288** |
| Peticiones reales | 4 | 4 | 1 (2/4 con slots) |
| VRAM | 31.535 MiB | 31.559 MiB | 29.474 MiB con visión |

## Single-stream

| Prueba | DFlash2 32K | DFlash2 52K | Strata 512K |
|---|---:|---:|---:|
| 2K/256: TTFT | **0,268 s** | — | 0,431 s |
| 2K/256: decode | 274,3 | — | **452,4** |
| 8K/256: TTFT | **0,652 s** | 0,637 s | 1,138 s |
| 8K/256: decode | 295,3 | 288,3 | **477,5** |
| 32K/256: TTFT | no cabe | **2,851 s** | 4,207 s |
| 32K/256: decode | no cabe | 248,7 | **451,1** |
| 64K/256: TTFT | no cabe | no cabe | **8,241 s** |
| 64K/256: decode | no cabe | no cabe | **442,3** |
| 505K: recuperación | no cabe | no cabe | **exacta, 75,7 s** |
| GSM8K 100 | **98/100** | **98/100** | **98/100** |
| Visión/tools | sí | sí | sí |

**Lectura:** Strata decodifica **+60–80%** más rápido y llega a 512K, pero
SGLang tiene mejor TTFT de prompt largo (2,85 s a 32K vs 4,21 s) y prefill más
rápido (~11k vs ~6,7–7,7k tok/s). Para respuestas cortas, SGLang puede ganar
end-to-end; para decodes largos o contexto >52K, Strata.

## Concurrencia

| Prueba | SGLang DFlash2 | Strata |
|---|---:|---:|
| c=4, 2K/256 | **447–460 tok/s** | — |
| c=4, 8K/256 | — | 121,8 tok/s |
| c=2, 8K/256 | — | 122,1 tok/s |

El batch de Strata abre los slots pero no escala en este modelo: se queda en
~122 tok/s agregados con 2 o 4 slots. SGLang DFlash2 mantiene 447–460 tok/s
con 4 peticiones. **Para agentes concurrentes, SGLang.**

## Recomendación

- **Un usuario / contexto máximo / decode largo:** Strata 512K + YaRN.
- **Cuatro clientes / agentes / throughput:** SGLang DFlash2 (32K BF16 o
  52K FP8).
- **Calidad:** empate 98/100 en GSM8K; Strata usa IQ4_XS + `--compat-bf16`,
  SGLang usa NVFP4 con KV BF16/FP8.
- **Visión/tools/reasoning:** ambos validados.
- **VRAM:** Strata deja 3,1–4,7 GiB libres; SGLang va al límite (~31,5 GiB).

## Reproducir

```bash
# Strata
cd /home/server/models/qwen4-strata
./run.sh 512k
OUT=results/512k-yarn ./bench.sh
OUT=results/512k-yarn ./quality.sh

# SGLang: pesos borrados; no reproducible sin volver a descargarlos.
```

Resultados crudos: `results/sglang/` (DFlash2, MTP, tune, quality) y
`results/` de este repo para Strata (ver `results/README.md`).
