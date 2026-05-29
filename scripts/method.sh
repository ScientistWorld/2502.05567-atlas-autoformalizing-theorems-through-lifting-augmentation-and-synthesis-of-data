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
export PATH="/home/user/.elan/bin:$PATH"
export LAKE_PATH="/home/user/.elan/bin/lake"
export ATLAS_NUM_RETURN_SEQUENCES="${ATLAS_NUM_RETURN_SEQUENCES:-32}"
export ATLAS_GENERATE_TEMPERATURE="${ATLAS_GENERATE_TEMPERATURE:-0.6}"
export ATLAS_GENERATE_TOP_P="${ATLAS_GENERATE_TOP_P:-0.9}"
export ATLAS_GENERATED_SIZE="${ATLAS_GENERATED_SIZE:-8}"
export ATLAS_OUTPUT_DIR="${ATLAS_OUTPUT_DIR:-checkpoints/atlas_lifted_qwen_lora}"

python method/atlas_local_generation.py \
  --num-statements "$ATLAS_GENERATED_SIZE" \
  --output-dir data/generated_atlas/round_1 \
  --require-lean

python method/atlas_pipeline.py prepare \
  --train-size "${ATLAS_TRAIN_SIZE:-8192}" \
  --valid-size "${ATLAS_VALID_SIZE:-256}" \
  --eval-size "${ATLAS_EVAL_SIZE:-64}" \
  --extra-data data/generated_atlas/round_1/dataset_total.json

python method/atlas_pipeline.py prepare-benchmark \
  --benchmark data/benchmarks/minif2f.jsonl \
  --output data/processed/minif2f_test.json \
  --split test \
  --eval-size "${ATLAS_EVAL_SIZE:-64}"

if [ -f data/benchmarks/putnam.jsonl ]; then
  python method/atlas_pipeline.py prepare-benchmark \
    --benchmark data/benchmarks/putnam.jsonl \
    --output data/processed/putnam_test.json \
    --split "" \
    --eval-size "${ATLAS_EVAL_SIZE:-64}"
fi

python method/atlas_pipeline.py train \
  --output-dir "$ATLAS_OUTPUT_DIR" \
  --epochs "${ATLAS_EPOCHS:-1}" \
  --batch-size "${ATLAS_BATCH_SIZE:-1}" \
  --grad-accum "${ATLAS_GRAD_ACCUM:-16}" \
  --max-length "${ATLAS_MAX_LENGTH:-768}"

python method/atlas_pipeline.py generate \
  --adapter-path "$ATLAS_OUTPUT_DIR" \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/proofnet_test.json

python method/atlas_pipeline.py generate \
  --adapter-path "$ATLAS_OUTPUT_DIR" \
  --eval-file minif2f_test.json \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/minif2f_test.json

EVAL_ARGS=(--method-minif2f predictions/atlas_qwen_lora/minif2f_test.json)
if [ -f data/processed/putnam_test.json ]; then
  python method/atlas_pipeline.py generate \
    --adapter-path "$ATLAS_OUTPUT_DIR" \
    --eval-file putnam_test.json \
    --temperature "$ATLAS_GENERATE_TEMPERATURE" \
    --top-p "$ATLAS_GENERATE_TOP_P" \
    --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
    --output predictions/atlas_qwen_lora/putnam_test.json
  EVAL_ARGS+=(--method-putnam predictions/atlas_qwen_lora/putnam_test.json)
fi

bash scripts/evaluate.sh "${EVAL_ARGS[@]}" --score-optional-benchmarks
