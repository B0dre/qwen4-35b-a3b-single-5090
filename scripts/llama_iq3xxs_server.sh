#!/usr/bin/env bash
# llama.cpp b13026 + Qwen4 IQ3_XXS GSQ-RCO + ngram Q8.
# Usage: LLAMA_ROOT=... ./scripts/llama_iq3xxs_server.sh 1m|512k|256k
set -Eeuo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
PROFILE="${1:-1m}"
LLAMA_ROOT="${LLAMA_ROOT:-/home/server/models/llama.cpp-b13026}"
MODEL_ROOT="${MODEL_ROOT:-/home/server/models/qwen4-gguf}"
IQ3="$MODEL_ROOT/ISTA-GSQ-RCO-IQ3_XXS"
PORT="${PORT:-7860}"

case "$PROFILE" in
  1m)   CTX=1048576; KV=q4_0; BATCH=256 ;;
  512k) CTX=524288;  KV=q4_0; BATCH=256 ;;
  256k) CTX=262144;  KV=q8_0; BATCH=512 ;;
  *) echo "usage: $0 1m|512k|256k" >&2; exit 2 ;;
esac

[[ -f "$IQ3/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf" ]] || {
  echo "missing model in $IQ3" >&2; exit 1;
}
[[ -f "$IQ3/ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf" ]] || {
  echo "missing ngram Q8 in $IQ3/ngram" >&2; exit 1;
}
ln -sfn ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf \
  "$IQ3/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf"

LIB="$LLAMA_ROOT/lib/cudart-llama-b13026-bin-ubuntu-cuda-13.5-x64"
BIN="$LLAMA_ROOT/bin/llama-b13026/llama-server"
[[ -x "$BIN" ]] || { echo "missing $BIN" >&2; exit 1; }
export LD_LIBRARY_PATH="$LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

exec "$BIN" \
  -m "$IQ3/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf" \
  --alias qwen4 -ngl 99 -c "$CTX" \
  -ctk "$KV" -ctv "$KV" -fa on --fit off \
  -b "$BATCH" -ub "$BATCH" --parallel 1 \
  --host 0.0.0.0 --port "$PORT" --jinja --no-warmup
