#!/usr/bin/env bash
# Prepare the Qwen4-35B-A3B files for Strata qwen4-opt.
# Defaults prepare UD-IQ4_XS (the recipe winner). QUANT=Q4 also prepares UD-Q4_K_XL.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/.." && pwd)"
MODEL_ROOT="${MODEL_ROOT:-/home/server/models/qwen4-gguf}"
STRATA_ROOT="${STRATA_ROOT:-/home/server/models/Strata}"
PYTHON="${PYTHON:-/home/server/Escritorio/AI/sglang-main/.venv/bin/python}"
TOOLS="$STRATA_ROOT/terminal/tools"
QUANT="${QUANT:-IQ4}"

prepare_quant() {
  local q="$1" dir model trunk pack
  case "$q" in
    IQ4) dir="UD-IQ4_XS"; model="Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"; trunk="Qwen4-35B-A3B-UD-IQ4_XS-trunk40.gguf" ;;
    Q4)  dir="UD-Q4_K_XL"; model="Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"; trunk="Qwen4-35B-A3B-UD-Q4_K_XL-trunk40.gguf" ;;
    *) echo "QUANT must be IQ4 or Q4" >&2; exit 2 ;;
  esac
  pack="$MODEL_ROOT/$dir/pack-trunk40"
  [[ -f "$MODEL_ROOT/$dir/$model" ]] || { echo "missing $MODEL_ROOT/$dir/$model" >&2; exit 1; }

  if [[ ! -f "$MODEL_ROOT/$dir/$trunk" ]]; then
    "$PYTHON" "$TOOLS/qwen4_split_gguf.py" --gguf "$MODEL_ROOT/$dir/$model" --out "$MODEL_ROOT/$dir/$trunk"
  fi
  if [[ ! -f "$pack/index.txt" ]]; then
    "$PYTHON" "$TOOLS/iq_pack.py" --gguf "$MODEL_ROOT/$dir/$trunk" --out "$pack" --experts-bin --compat-bf16
  fi
  "$PYTHON" "$REPO_ROOT/scripts/fix_tokenizer.py" "$pack/tokenizer/tokenizer.json"

  echo "prepared $q: $MODEL_ROOT/$dir/$trunk | $pack"
}

prepare_mtp() {
  local mtp="$MODEL_ROOT/MTP/rt-q4_0-dvocab"
  [[ -f "$MODEL_ROOT/MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf" ]] || return 0
  if [[ ! -d "$mtp" ]]; then
    "$PYTHON" "$TOOLS/qwen4_mtp_rt.py" \
      --gguf "$MODEL_ROOT/MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf" --out "$mtp" --experts q4_0
  fi
  if [[ -f "$TOOLS/../data/draft_vocab_en.bin" ]]; then
    cp -f "$TOOLS/../data/draft_vocab_en.bin" "$mtp/draft_vocab.bin"
  fi
}

if [[ "$QUANT" == "all" ]]; then
  prepare_quant IQ4
  prepare_quant Q4
else
  prepare_quant "$QUANT"
fi
prepare_mtp

if [[ ! -f "$MODEL_ROOT/expert-profile-40x256.bin" ]]; then
  "$PYTHON" "$REPO_ROOT/scripts/make_profile.py" --out "$MODEL_ROOT/expert-profile-40x256.bin"
fi
echo "done. MODEL_ROOT=$MODEL_ROOT STRATA_ROOT=$STRATA_ROOT"
