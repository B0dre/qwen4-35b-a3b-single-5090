#!/usr/bin/env bash
# Official Strata 0.2.26 long-context suite: 512K and 1M, IQ4_XS and Q4_K_XL.
# Run only with the GPU free. Starts/stops the server per profile.
set -Eeuo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PYTHON="${PYTHON:-/home/server/Escritorio/AI/sglang-main/.venv/bin/python}"
OUTROOT="$ROOT/results/official-long"
PORT="${PORT:-7860}"
mkdir -p "$OUTROOT"

if ss -ltn 2>/dev/null | grep -q ":$PORT "; then
  echo "ERROR: port $PORT is busy" >&2; exit 1
fi

stop_server() { "$ROOT/run.sh" stop >/dev/null 2>&1 || true; }

start_profile() {
  local p="$1"
  echo "== start $p =="
  "$ROOT/run.sh" start "$p"
}

run_profile() {
  local p="$1" tokens="$2" out="$OUTROOT/$p"
  mkdir -p "$out"
  trap 'stop_server' EXIT
  start_profile "$p"

  echo "== bench $p =="
  for spec in "2048 c1-2k" "8192 c1-8k" "32768 c1-32k" "65536 c1-64k"; do
    set -- $spec
    "$PYTHON" "$ROOT/scripts/bench_qwen4.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
      --input-len "$1" --output-len 256 --concurrency 1 --num-prompts 3 \
      --label "$2" --out "$out/$2.json"
  done

  echo "== quality $p =="
  "$PYTHON" "$ROOT/scripts/eval_gsm8k.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
    --data "$ROOT/data/gsm8k_test.jsonl" --limit 100 --max-tokens 1536 \
    --reasoning-effort high --seed 42 --out "$out/gsm8k-100.json"
  "$PYTHON" "$ROOT/scripts/smoke_full.py" --base-url "http://127.0.0.1:$PORT" --model qwen4

  echo "== long context $p ($tokens tokens) =="
  "$PYTHON" "$ROOT/scripts/longctx.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
    --tokens "$tokens" --out "$out/longctx.json"

  stop_server
  trap - EXIT
  echo "== done $p =="
}

# 512K profiles test a 505K needle; 1M profiles test a 1M needle.
for p in official-q4-512k official-iq4-512k official-q4-1m official-iq4-1m; do
  case "$p" in
    *-512k) run_profile "$p" 505000 ;;
    *-1m)   run_profile "$p" 1000000 ;;
  esac
done

"$PYTHON" - <<'EOF'
import json, pathlib
root = pathlib.Path('/home/server/models/qwen4-35b-a3b-single-5090/results/official-long')
print('\n== OFFICIAL LONG SUMMARY ==')
for p in ('official-q4-512k','official-iq4-512k','official-q4-1m','official-iq4-1m'):
    d = root / p
    q = json.loads((d / 'gsm8k-100.json').read_text())['summary']
    lc = json.loads((d / 'longctx.json').read_text())
    print(f"{p}: GSM8K {q['correct']}/100  needle {lc['prompt_tokens']} tok  {lc['wall_s']}s  ok={lc['code_ok']}")
    for name in ('c1-2k','c1-8k','c1-32k','c1-64k'):
        s = json.loads((d / f'{name}.json').read_text())['summary']
        print(f"  {name}: TTFT {s['ttft_median_s']:.3f}s  decode {s['decode_median_tps']:.1f} tok/s  VRAM {s['vram_peak_mib']} MiB")
EOF
