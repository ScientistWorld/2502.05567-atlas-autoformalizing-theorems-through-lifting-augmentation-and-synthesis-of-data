#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh <name>

set -e

cd /home/user

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export ATLAS_NUM_RETURN_SEQUENCES="${ATLAS_NUM_RETURN_SEQUENCES:-32}"
export ATLAS_GENERATE_TEMPERATURE="${ATLAS_GENERATE_TEMPERATURE:-0.6}"
export ATLAS_GENERATE_TOP_P="${ATLAS_GENERATE_TOP_P:-0.9}"

python method/atlas_pipeline.py prepare \
  --train-size "${ATLAS_TRAIN_SIZE:-8192}" \
  --valid-size "${ATLAS_VALID_SIZE:-256}" \
  --eval-size "${ATLAS_EVAL_SIZE:-64}"

python method/atlas_pipeline.py generate \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/base_qwen/proofnet_test.json

mkdir -p tmp scoring
bash scripts/evaluate.sh \
  --baseline-only \
  --output tmp/baseline_scores.json \
  --diagnostics-output scoring/baseline_diagnostics.json
