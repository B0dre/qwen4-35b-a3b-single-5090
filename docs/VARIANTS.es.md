# Qwen4-35B-A3B 256K: IQ4_XS vs Q4_K_XL en RTX 5090

Comparación medida el **2026-12-04** con el mismo motor Strata 0.1.73, mismo
contexto y mismos flags. Objetivo: decidir si merece la pena subir de
`UD-IQ4_XS` a `UD-Q4_K_XL` a 256K con visión y tools.

> **Actualización con Strata oficial 0.2.26:** con el motor oficial 0.1.74,
> `Q4_K_XL` hizo **99/100** (3 de 3 pasadas) frente a **98/100** de IQ4_XS, y
> fue ~5% más rápido a 2–32K pero ~5% más lento a 64K y +4 GB de VRAM. El Loop
> no mejoró GSM8K y fue ~2,5× más lento. Ver
> [OFFICIAL-0.2.26.es.md](OFFICIAL-0.2.26.es.md).
> La conclusión de esta página aplica al build custom 0.1.73.

## Configuración idéntica

| | IQ4_XS | Q4_K_XL |
|---|---|---|
| Perfil | `server-256k.json` | `server-256k-q4kxl.json` |
| Contexto | 262.144 | 262.144 |
| KV | int8 | int8 |
| Prefill | 1024 | 1024 |
| MTP | Q4_0 + draft vocab | Q4_0 + draft vocab |
| Visión | GPU | GPU |
| Tools | sí | sí |
| Expertos en VRAM | 16,25 GiB | 19,92 GiB |

## Velocidad (c=1, 256 tokens)

| Prueba | IQ4_XS | Q4_K_XL | Diferencia |
|---|---:|---:|---:|
| 2K TTFT | 0,430 s | 0,433 s | +0,7% |
| 2K decode | 408,1 tok/s | **426,3 tok/s** | +4,5% |
| 8K TTFT | **1,284 s** | 1,296 s | +0,9% |
| 8K decode | 428,2 tok/s | **433,3 tok/s** | +1,2% |
| 32K TTFT | **4,641 s** | 4,771 s | +2,8% |
| 32K decode | **452,8 tok/s** | 443,9 tok/s | −2,0% |
| 64K TTFT | **8,843 s** | 9,112 s | +3,0% |
| 64K decode | **423,9 tok/s** | 403,4 tok/s | −4,8% |
| VRAM pico | **24.531 MiB** | 28.607 MiB | **+4.076 MiB** |

2K/8K: 3 prompts. 32K/64K: media de 3 prompts (la primera pasada de 1 prompt
dio un 32K anómalo; se repitió).

## Calidad (GSM8K 100)

| | IQ4_XS | Q4_K_XL |
|---|---:|---:|
| Aciertos | **98/100** | **98/100** |
| Fallos de parseo | 0 | 0 |
| Wall | **79,8 s** | 83,9 s |
| Fallos | #42, #63 | #42, #56 |

Ambos fallan **#42** (respuesta 240, oro 150). IQ4_XS falla #63 (30, oro 45);
Q4_K_XL falla #56 (16,5, oro 16). Neto: **empate**.

## Visión, tools y reasoning

Los dos perfiles pasaron el smoke completo:

- Imagen 512×512 con “42” → `42`.
- `get_weather` Madrid + `get_time` París en paralelo, JSON válido.
- Reasoning `off` / `low` / `high` correcto.

## Conclusión (build custom 0.1.73)

**Con el build custom, no merece la pena subir a Q4_K_XL a 256K.** El GSM8K
queda igual (98/100), no hay ganancia de velocidad consistente y cuesta
**+4 GB de VRAM**; a 32K/64K es ligeramente más lento. Además, a 512K Q4_K_XL
probablemente no cabría. Con el motor oficial 0.2.26 la balanza cambia solo un
punto de GSM8K (99 vs 98), insuficiente para migrar el diario; ver la
comparativa oficial.

IQ4_XS se queda como titular a 256K y 512K. Q4_K_XL queda descargado y con pack
listo por si una tarea concreta muestra una mejora de calidad que GSM8K no
captura; no se carga por defecto.

## Reproducir

```bash
# desde este repo, con la GPU libre:
./run.sh bench 256k
./run.sh bench 256k-q4kxl
```

Resultados crudos: `results/256k/` y `results/q4kxl-256k/`.
