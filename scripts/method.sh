#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

python method/atlas_pipeline.py prepare \
  --train-size "${ATLAS_TRAIN_SIZE:-2048}" \
  --valid-size "${ATLAS_VALID_SIZE:-128}" \
  --eval-size "${ATLAS_EVAL_SIZE:-32}"

python method/atlas_pipeline.py train \
  --epochs "${ATLAS_EPOCHS:-1}" \
  --batch-size "${ATLAS_BATCH_SIZE:-1}" \
  --grad-accum "${ATLAS_GRAD_ACCUM:-16}" \
  --max-length "${ATLAS_MAX_LENGTH:-768}"

python method/atlas_pipeline.py generate \
  --adapter-path checkpoints/atlas_qwen_lora \
  --output predictions/atlas_qwen_lora/proofnet_test.json

bash scripts/evaluate.sh
