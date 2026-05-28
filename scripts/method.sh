#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1

python method/atlas_pipeline.py prepare \
  --train-size "${ATLAS_TRAIN_SIZE:-2048}" \
  --valid-size "${ATLAS_VALID_SIZE:-128}" \
  --eval-size "${ATLAS_EVAL_SIZE:-32}"

python method/atlas_pipeline.py prepare-benchmark \
  --benchmark data/benchmarks/minif2f.jsonl \
  --output data/processed/minif2f_test.json \
  --split test \
  --eval-size "${ATLAS_EVAL_SIZE:-32}"

if [ -f data/benchmarks/putnam.jsonl ]; then
  python method/atlas_pipeline.py prepare-benchmark \
    --benchmark data/benchmarks/putnam.jsonl \
    --output data/processed/putnam_test.json \
    --split test \
    --eval-size "${ATLAS_EVAL_SIZE:-32}"
fi

python method/atlas_pipeline.py train \
  --epochs "${ATLAS_EPOCHS:-1}" \
  --batch-size "${ATLAS_BATCH_SIZE:-1}" \
  --grad-accum "${ATLAS_GRAD_ACCUM:-16}" \
  --max-length "${ATLAS_MAX_LENGTH:-768}"

python method/atlas_pipeline.py generate \
  --adapter-path checkpoints/atlas_qwen_lora \
  --temperature "${ATLAS_GENERATE_TEMPERATURE:-0}" \
  --top-p "${ATLAS_GENERATE_TOP_P:-0.9}" \
  --num-return-sequences "${ATLAS_NUM_RETURN_SEQUENCES:-1}" \
  --output predictions/atlas_qwen_lora/proofnet_test.json

python method/atlas_pipeline.py generate \
  --adapter-path checkpoints/atlas_qwen_lora \
  --eval-file minif2f_test.json \
  --temperature "${ATLAS_GENERATE_TEMPERATURE:-0}" \
  --top-p "${ATLAS_GENERATE_TOP_P:-0.9}" \
  --num-return-sequences "${ATLAS_NUM_RETURN_SEQUENCES:-1}" \
  --output predictions/atlas_qwen_lora/minif2f_test.json

EVAL_ARGS=(--method-minif2f predictions/atlas_qwen_lora/minif2f_test.json)
if [ -f data/processed/putnam_test.json ]; then
  python method/atlas_pipeline.py generate \
    --adapter-path checkpoints/atlas_qwen_lora \
    --eval-file putnam_test.json \
    --temperature "${ATLAS_GENERATE_TEMPERATURE:-0}" \
    --top-p "${ATLAS_GENERATE_TOP_P:-0.9}" \
    --num-return-sequences "${ATLAS_NUM_RETURN_SEQUENCES:-1}" \
    --output predictions/atlas_qwen_lora/putnam_test.json
  EVAL_ARGS+=(--method-putnam predictions/atlas_qwen_lora/putnam_test.json)
fi

bash scripts/evaluate.sh "${EVAL_ARGS[@]}"
