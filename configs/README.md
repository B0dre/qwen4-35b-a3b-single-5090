# Config templates / Plantillas de configuración

These JSON files are templates. `run.sh` replaces:

- `@MODEL_ROOT@` → `$MODEL_ROOT` (default `/home/server/models/qwen4-gguf`)
- `@STRATA_ROOT@` → `$STRATA_ROOT` (default `/home/server/models/Strata`)
- `@OFFICIAL_ROOT@` → `$OFFICIAL_ROOT` (default `/home/server/models/strata-official-0.2.26`)
- `@REPO_ROOT@` → this repository

and writes the runnable config to `.runtime/server-<profile>.json`.

| Profile | Config | Notes |
|---|---|---|
| `512k` | `server-512k.json` | best recipe: IQ4_XS, YaRN ×2, vision GPU |
| `256k` | `server-256k.json` | IQ4_XS, no YaRN, lower VRAM |
| `256k-q4kxl` | `server-256k-q4kxl.json` | optional Q4_K_XL comparison |
| `official-*` | `official-0.2.26/server-*.json` | official 0.1.74 engine, needs `OFFICIAL_ROOT`; 256K, 512K and 1M profiles |

Do not put real secrets in these files; use an untracked `.runtime` copy if you
add an API key.
