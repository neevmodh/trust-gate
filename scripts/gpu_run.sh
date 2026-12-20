#!/usr/bin/env bash
# Run Trust Gate against real Patram 1.5 on a Linux CUDA box (>= 20 GB VRAM).
# Usage:  HF_TOKEN=... bash scripts/gpu_run.sh [hf|vllm] [smoke|full]
# Accept the model terms first: https://huggingface.co/bharatgenai/Patram1.5-7B
set -euo pipefail
MODE="${1:-hf}"
SCOPE="${2:-smoke}"
: "${HF_TOKEN:?set HF_TOKEN (Hugging Face read token, after accepting the Patram terms)}"

# Kaggle/Colab already ship torch: set SKIP_TORCH=1 there to keep their CUDA build.
if [ "${SKIP_TORCH:-0}" = "1" ]; then
  python -m pip install -q -e ".[model,dev]" bitsandbytes
else
  python -m pip install -q -e ".[model,dev]" "torch==2.10.0" torchvision pillow bitsandbytes
fi

# Same seeds as the paper trail in APPROACH.md, so data is identical everywhere.
# Sizes fit the free Kaggle budget (~14 s per Patram call on 2x T4, 4 calls per page):
# dev 90 pages + test 180 pages + CORD 100 receipts = 370 pages, about 6 GPU hours.
python -m trustgate.synth.build --split dev  --n 30 --seed 1
python -m trustgate.synth.build --split test --n 60 --seed 2
python -m trustgate.synth.cord --n 100

LIMIT=()
[ "$SCOPE" = "smoke" ] && LIMIT=(--limit 6)
SPLITS="${SPLITS:-test cord dev}"  # most important first, in case the session runs out

if [ "$MODE" = "vllm" ]; then
  [ -d Patram1.5-7B ] || hf download bharatgenai/Patram1.5-7B --local-dir ./Patram1.5-7B --token "$HF_TOKEN"
  bash ./Patram1.5-7B/vllm_patch/launch_vllm.sh 0 8000 ./Patram1.5-7B
  echo "waiting for vLLM..."; until curl -sf localhost:8000/v1/models >/dev/null; do sleep 10; done
  for s in $SPLITS; do python -m trustgate.eval --split "$s" --backend vllm "${LIMIT[@]}"; done
else
  # one process, model loaded once, all splits
  python -m trustgate.eval --splits $SPLITS --backend hf "${LIMIT[@]}"
fi

echo "Raw Patram outputs are in results/raw/patram/. Copy that folder back and commit it:"
echo "anyone can then re-score with: python -m trustgate.eval --split test --backend cache"
