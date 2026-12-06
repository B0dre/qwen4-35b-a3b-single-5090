#!/usr/bin/env bash
# Qwen4-35B-A3B Single-5090 launcher.
# Usage:
#   ./run.sh serve [profile]      # foreground server
#   ./run.sh start [profile]      # background server + health wait
#   ./run.sh stop                 # stop the background server
#   ./run.sh bench [profile]      # start, run 2K/8K/32K/64K bench, stop
#   ./run.sh quality [profile]    # start, GSM8K 100 + vision/tools smoke, stop
#   ./run.sh longctx [profile]    # start, 505K needle test, stop
#   ./run.sh doctor [profile]     # check files without touching the GPU
#   ./run.sh render [profile]     # render .runtime config only
# Profiles: 512k (default), 256k, 256k-q4kxl,
#           official-iq4-256k, official-iq4-256k-loop,
#           official-q4-256k, official-q4-256k-loop
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODEL_ROOT="${MODEL_ROOT:-/home/server/models/qwen4-gguf}"
STRATA_ROOT="${STRATA_ROOT:-/home/server/models/Strata}"
OFFICIAL_ROOT="${OFFICIAL_ROOT:-/home/server/models/strata-official-0.2.26}"
PYTHON="${PYTHON:-/home/server/Escritorio/AI/sglang-main/.venv/bin/python}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-7860}"
RUNTIME="$REPO_ROOT/.runtime"
LOGDIR="$REPO_ROOT/results/logs"
PIDFILE="$REPO_ROOT/server.pid"
mkdir -p "$RUNTIME" "$LOGDIR"

profile="${2:-512k}"
case "${1:-serve}" in
  serve|start|stop|bench|quality|longctx|doctor|render) ;;
  *) echo "usage: $0 {serve|start|stop|bench|quality|longctx|doctor|render} [profile]" >&2; exit 2 ;;
esac

config_source() {
  local p="$1"
  if [[ "$p" == official-* ]]; then
    echo "$REPO_ROOT/configs/official-0.2.26/server-${p#official-}.json"
  else
    echo "$REPO_ROOT/configs/server-$p.json"
  fi
}

server_root() {
  local p="$1"
  if [[ "$p" == official-* ]]; then echo "$OFFICIAL_ROOT/terminal"; else echo "$STRATA_ROOT/terminal"; fi
}

render_config() {
  local p="$1" src dst
  src="$(config_source "$p")"
  dst="$RUNTIME/server-$p.json"
  [[ -f "$src" ]] || { echo "no existe $src" >&2; exit 1; }
  "$PYTHON" - "$src" "$dst" "$MODEL_ROOT" "$STRATA_ROOT" "$OFFICIAL_ROOT" "$REPO_ROOT" <<'PY'
import json, sys
src, dst, model, strata, official, repo = sys.argv[1:7]
text = open(src).read()
for key, value in (("@MODEL_ROOT@", model), ("@STRATA_ROOT@", strata),
                   ("@OFFICIAL_ROOT@", official), ("@REPO_ROOT@", repo)):
    text = text.replace(key, value)
json.loads(text)
open(dst, "w").write(text)
PY
  echo "$dst"
}

doctor() {
  local p="$1" cfg
  cfg="$(render_config "$p")"
  "$PYTHON" - "$cfg" <<'PY'
import json, os, sys
cfg = json.load(open(sys.argv[1]))
args = cfg["args"]
def get(k):
    return args[args.index(k)+1] if k in args else None
paths = [cfg["exe"], get("--pack"), get("--native"), get("--native-dense-gguf"),
         get("--ple-gguf"), get("--expert-profile"), cfg["tokenizer"],
         cfg["vision"]["exe"], cfg["vision"]["mmproj"], cfg["vision"]["model"]]
paths += [cfg.get("qwen4_mtp"), cfg.get("qwen4_loop")]
missing = [p for p in paths if p and not os.path.exists(p)]
for p in paths:
    if p: print(("OK   " if os.path.exists(p) else "MISS "), p)
print("PROFILE", cfg.get("model_name"), "context", get("--max-context"))
if missing: sys.exit(1)
PY
}

wait_health() {
  for _ in $(seq 1 300); do
    if curl -fsS --max-time 3 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
      echo "health OK on :$PORT"; return 0
    fi
    if [[ -f "$PIDFILE" ]] && ! kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
      echo "server died; last log:" >&2; tail -80 "$LOGDIR/$(basename "$1")" >&2 || true; return 1
    fi
    sleep 2
  done
  echo "timeout waiting for :$PORT" >&2; return 1
}

start_bg() {
  local p="$1" cfg root log
  if ss -ltn 2>/dev/null | grep -q ":$PORT "; then
    echo "port $PORT is already in use" >&2; exit 1
  fi
  cfg="$(render_config "$p")"
  log="$LOGDIR/$p.log"
  rm -f "$PIDFILE"
  # run.sh serve writes its own PID before exec'ing the server; setsid makes it
  # the leader of a process group so stop_bg can stop the engine child too.
  ( cd "$REPO_ROOT" && setsid "$REPO_ROOT/run.sh" serve "$p" >"$log" 2>&1 & )
  for _ in $(seq 1 100); do [[ -s "$PIDFILE" ]] && break; sleep 0.1; done
  wait_health "$log"
}

stop_bg() {
  local pid
  [[ -f "$PIDFILE" ]] || return 0
  pid="$(cat "$PIDFILE")"
  if kill -0 "$pid" 2>/dev/null; then
    echo "stopping $pid"
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
    for _ in $(seq 1 60); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    kill -KILL -- "-$pid" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
  fi
  rm -f "$PIDFILE"
}

run_suite() {
  local p="$1" mode="$2" out
  start_bg "$p"
  trap 'stop_bg' EXIT
  out="${OUT:-$REPO_ROOT/results/runs/$(date +%Y%m%dT%H%M%S)-$p}"
  mkdir -p "$out"
  case "$mode" in
    bench)
      "$PYTHON" "$REPO_ROOT/scripts/bench_qwen4.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
        --input-len 2048  --output-len 256 --concurrency 1 --num-prompts 3 --label "c1-2k"  --out "$out/c1-2k.json"
      "$PYTHON" "$REPO_ROOT/scripts/bench_qwen4.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
        --input-len 8192  --output-len 256 --concurrency 1 --num-prompts 3 --label "c1-8k"  --out "$out/c1-8k.json"
      "$PYTHON" "$REPO_ROOT/scripts/bench_qwen4.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
        --input-len 32768 --output-len 256 --concurrency 1 --num-prompts 3 --label "c1-32k" --out "$out/c1-32k.json"
      "$PYTHON" "$REPO_ROOT/scripts/bench_qwen4.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
        --input-len 65536 --output-len 256 --concurrency 1 --num-prompts 3 --label "c1-64k" --out "$out/c1-64k.json"
      ;;
    quality)
      "$PYTHON" "$REPO_ROOT/scripts/eval_gsm8k.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
        --data "$REPO_ROOT/data/gsm8k_test.jsonl" --limit 100 --max-tokens 1536 \
        --reasoning-effort high --seed 42 --out "$out/gsm8k-100.json"
      "$PYTHON" "$REPO_ROOT/scripts/smoke_full.py" --base-url "http://127.0.0.1:$PORT" --model qwen4
      ;;
    longctx)
      "$PYTHON" "$REPO_ROOT/scripts/longctx.py" --base-url "http://127.0.0.1:$PORT" --model qwen4 \
        --tokens 505000 --out "$out/longctx-505k.json"
      ;;
  esac
  stop_bg
  trap - EXIT
  echo "results: $out"
}

case "${1:-serve}" in
  serve)
    cfg="$(render_config "$profile")"
    root="$(server_root "$profile")"
    echo $$ > "$PIDFILE"
    cd "$root"
    exec "$PYTHON" serve/server.py --engine strata --config "$cfg" --host "$HOST" --port "$PORT"
    ;;
  start) start_bg "$profile" ;;
  stop) stop_bg ;;
  bench) run_suite "$profile" bench ;;
  quality) run_suite "$profile" quality ;;
  longctx) run_suite "$profile" longctx ;;
  doctor) doctor "$profile" ;;
  render) render_config "$profile" ;;
esac
