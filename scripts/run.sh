#!/bin/bash
# Example job script submitted via the end-of-turn YAML block.
#
# This runs inside the compute container with:
#   - Your workspace mounted at /home/user
#   - GPU(s) available
#   - No internet access
#
# Make sure all data, code, and dependencies are already in the
# workspace or baked into the container before submitting.

set -e

cd /home/user

# Compute nodes have no internet. Force local-only Hugging Face behavior so a
# missing model/tokenizer fails immediately instead of hanging on a network call.
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1

export ATLAS_TRAIN_SIZE="${ATLAS_TRAIN_SIZE:-8192}"
export ATLAS_VALID_SIZE="${ATLAS_VALID_SIZE:-256}"
export ATLAS_EVAL_SIZE="${ATLAS_EVAL_SIZE:-64}"
export ATLAS_GENERATE_TEMPERATURE="${ATLAS_GENERATE_TEMPERATURE:-0.6}"
export ATLAS_GENERATE_TOP_P="${ATLAS_GENERATE_TOP_P:-0.9}"
export ATLAS_NUM_RETURN_SEQUENCES="${ATLAS_NUM_RETURN_SEQUENCES:-8}"

python method/atlas_pipeline.py prepare \
  --train-size "$ATLAS_TRAIN_SIZE" \
  --valid-size "$ATLAS_VALID_SIZE" \
  --eval-size "$ATLAS_EVAL_SIZE"

python method/atlas_pipeline.py prepare-benchmark \
  --benchmark data/benchmarks/minif2f.jsonl \
  --output data/processed/minif2f_test.json \
  --split test \
  --eval-size "$ATLAS_EVAL_SIZE"

python method/atlas_pipeline.py generate \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/base_qwen/proofnet_test.json

python method/atlas_pipeline.py generate \
  --adapter-path checkpoints/atlas_qwen_lora \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/proofnet_test.json

python method/atlas_pipeline.py generate \
  --adapter-path checkpoints/atlas_qwen_lora \
  --eval-file minif2f_test.json \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/minif2f_test.json

bash scripts/evaluate.sh
