# Qwen4-35B-A3B 256K en Strata oficial 0.2.26: IQ4_XS vs Q4_K_XL + Loop

Comparación con el **motor oficial 0.1.74** (release 0.2.26), 256K, KV int8,
prefill 1024, visión GPU, tools y MTP (salvo donde Loop lo desactiva).
Medido en la RTX 5090 de 32 GB el **2026-12-04**.

## Perfiles

| Perfil | Modelo | Loop | MTP |
|---|---|---|---|
| `iq4-256k` | UD-IQ4_XS | off | on |
| `iq4-256k-loop` | UD-IQ4_XS | on | off |
| `q4-256k` | UD-Q4_K_XL | off | on |
| `q4-256k-loop` | UD-Q4_K_XL | on | off |

## Calidad GSM8K 100

| Perfil | Aciertos | Fallos | Wall |
|---|---:|---|---:|
| `iq4-256k` | **98/100** | #42, #47 | 68,5 s |
| `iq4-256k-loop` | **98/100** | #42, #47 | 170,8 s |
| `q4-256k` | **99/100** | #42 | **71,2 s** |
| `q4-256k-loop` | **98/100** | #42, #47 | 187,8 s |

`q4-256k` se repitió **3 veces**: 99/100 las tres, siempre fallando solo #42.
`iq4-256k` se repitió **3 veces**: 98/100 las tres, fallando #42 y #47. La
ventaja de Q4_K_XL es real pero pequeña: **+1 pregunta**, no el ~15% que se
comentaba. El Loop no recuperó #47.

## Velocidad (c=1, 256 tokens)

| Prueba | IQ4_XS | Q4_K_XL | Diferencia |
|---|---:|---:|---:|
| 2K TTFT | **0,404 s** | 0,428 s | +5,9% |
| 2K decode | 375,7 tok/s | **399,4 tok/s** | +6,3% |
| 8K TTFT | **1,280 s** | 1,289 s | +0,7% |
| 8K decode | 386,5 tok/s | **409,3 tok/s** | +5,9% |
| 32K TTFT | **4,639 s** | 4,830 s | +4,1% |
| 32K decode | 383,5 tok/s | **401,6 tok/s** | +4,7% |
| 64K TTFT | **8,699 s** | 8,903 s | +2,3% |
| 64K decode | **357,4 tok/s** | 339,1 tok/s | −5,1% |
| VRAM pico | **25.807 MiB** | 29.883 MiB | **+4.076 MiB** |

Q4_K_XL es algo más rápido a 2K/8K/32K y algo más lento a 64K; el TTFT es
ligeramente peor. La VRAM es el coste grande: a 256K deja solo ~2,3 GB libres
frente a ~6,4 GB de IQ4_XS.

### Loop

El bench de velocidad usa `reasoning_effort=off`, y el Loop se bypassa con
Effort Off; además, el perfil Loop arranca **sin MTP**. Por eso las cifras de
decode de los perfiles Loop no miden el coste del Loop, sino la falta de MTP.
El coste real se ve en GSM8K con reasoning high: **170,8 s / 187,8 s** frente a
68,5 s / 71,2 s. El Loop no mejora la calidad en esta prueba y multiplica la
latencia por ~2,5.

## Oficial vs build custom 0.1.73

Con el build `qwen4-opt` 0.1.73, IQ4_XS 256K hacía 408/428/451/424 tok/s
(2K/8K/32K/64K). El motor oficial 0.1.74, con la misma config, hace
376/387/384/357. **El oficial es ~8–16% más lento en single-stream** en esta
máquina; la release avisa de que las mejoras de rendimiento llegan en la
próxima actualización.

## Conclusión

- **Calidad:** Q4_K_XL gana por **1 pregunta** (99 vs 98), consistente en 3
  pasadas. No es una mejora de 15%; es marginal.
- **Velocidad:** Q4_K_XL gana ~5% a 2–32K, pierde ~5% a 64K y usa +4 GB.
- **Contexto:** después validamos 512K y 1M: ambos quants recuperan 1M exacto.
  Q4_K_XL 1M hace 99/100 pero está a 31,9 GB (al límite); IQ4_XS 1M hace 98/100
  con 24,3 GB. Ver [OFFICIAL-LONG.es.md](OFFICIAL-LONG.es.md).
- **Loop:** no mejora GSM8K y cuesta ~2,5×; no compensa para uso general.
- **Migración:** el motor oficial 0.1.74 es más lento que nuestro build custom
  0.1.73. No conviene migrar el servicio diario todavía.

**Recomendación:** mantener el build custom + IQ4_XS como titular diario
(velocidad y 512K). Usar Q4_K_XL oficial 256K/1M como perfil de máxima calidad
si +1 GSM8K justifica +4 GB y la pérdida de velocidad; para 1M con margen, IQ4_XS.
El Loop queda aparcado hasta que haya una mejora de rendimiento o un bench más
difícil que demuestre su utilidad.

## Reproducir

```bash
cd /home/server/models/strata-official-0.2.26
./compare-official-256k.sh
# verificación de calidad:
# results/official/verify-256k/{q4-256k,iq4-256k}/gsm8k-run{1,2,3}.json
```
