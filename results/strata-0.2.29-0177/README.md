# Strata 0.2.29 / engine 0.1.77 — Qwen4 512K receipts

Raw JSON receipts for the official **Strata 0.2.29 (engine 0.1.77)** A/B on
one RTX 5090 32 GB, 2026-12-08. See
[`../../docs/OFFICIAL-0.2.29.en.md`](../../docs/OFFICIAL-0.2.29.en.md) /
[es](../../docs/OFFICIAL-0.2.29.es.md).

Recibos JSON del A/B de **Strata oficial 0.2.29 (motor 0.1.77)** en una RTX
5090 de 32 GB, 8/12/2026. Ver
[`../../docs/OFFICIAL-0.2.29.es.md`](../../docs/OFFICIAL-0.2.29.es.md) /
[en](../../docs/OFFICIAL-0.2.29.en.md).

## Final profile / perfil final

`UD-IQ4_XS`, 512K, int8 KV, **prefill 4096**, new Qwen MTP (Q8_0 native,
40,525-token English draft vocab, `--spec 4 --spec-min-p 0.5`), GPU vision,
tools. 28,129 MiB VRAM. GSM8K 100: **99/100** (#42 only).

## Files

| File | Test |
|---|---|
| `iq4xs-mtp-p4096/longctx-64k.json` | 64K, 256 out, prefill 4096 |
| `iq4xs-mtp-p4096/longctx-131k.json` | 131K, 256 out |
| `iq4xs-mtp-p4096/longctx-256k.json` | 256K, 256 out |
| `iq4xs-mtp-p4096/longctx-384k.json` | 384K, 126 out (early stop) |
| `iq4xs-mtp-p4096/longctx-505k.json` | 505K, 256 out |
| `iq4xs-mtp-p4096/needle-505k.json` | 505K needle, exact |
| `iq4xs-mtp-p1024/longctx-*.json` | the same 64K–505K with prefill 1024 |
| `gsm8k-100.json` | GSM8K 100, 99/100, #42 |
| `gsq-iq3s/longctx-*.json` | GSQ-RCO IQ3_S 64K/256K/505K + warm 64K |
| `dflash2/longctx-64k-conf05.json` | DFlash2 at 64K, draft-conf 0.5 |
| `dflash2/longctx-64k-conf035.json` | DFlash2 at 64K, draft-conf 0.35 |
| `logs/` | engine starts for the three profiles |

## Speed / velocidad

**IQ4_XS + MTP + prefill 4096** (256 tokens out):

| Context | Prefill tok/s | Decode tok/s |
|---|---:|---:|
| 64K | **13,381** | **397.1** |
| 131K | 10,958 | 364.1 |
| 256K | 11,921 | 353.5 |
| 384K | 10,569 | 216.3 (126 out) |
| 505K | 9,461 | 124.5 |

**GSQ-RCO IQ3_S** (16.6 GB, 23,497 MiB VRAM): 64K 12,428 / 195.4 warm;
256K 11,316 / 137.9; 505K 9,545 / 136.6.

**DFlash2**: 64K text 339.3 (conf 0.5) / 327.2 (conf 0.35) vs MTP 362.6;
short code 444–463 vs 453–467. Not selected.

## Notes

- The old custom 0.1.73 131K–505K decode numbers were 7-token samples; the
  0.1.77 rows are 256-token sustained runs.
- `--prefill 4096` improves prefill +17 % to +40 % over 1024 and is the profile
  used by Control.
- The official 0.2.29 server accepts `model: qwen4` even though `/v1/models`
  lists `qwen4-35b-a3b-ud-iq4_xs`.
