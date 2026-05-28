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

export ATLAS_TRAIN_SIZE="${ATLAS_TRAIN_SIZE:-32768}"
export ATLAS_VALID_SIZE="${ATLAS_VALID_SIZE:-512}"
export ATLAS_EVAL_SIZE="${ATLAS_EVAL_SIZE:-96}"
export ATLAS_EPOCHS="${ATLAS_EPOCHS:-1}"
export ATLAS_BATCH_SIZE="${ATLAS_BATCH_SIZE:-1}"
export ATLAS_GRAD_ACCUM="${ATLAS_GRAD_ACCUM:-16}"
export ATLAS_MAX_LENGTH="${ATLAS_MAX_LENGTH:-768}"
export ATLAS_LEARNING_RATE="${ATLAS_LEARNING_RATE:-1e-5}"
export ATLAS_EVAL_STEPS="${ATLAS_EVAL_STEPS:-100}"
export ATLAS_SAVE_STEPS="${ATLAS_SAVE_STEPS:-256}"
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

python method/atlas_pipeline.py prepare-benchmark \
  --benchmark data/benchmarks/putnam.jsonl \
  --output data/processed/putnam_test.json \
  --split test \
  --eval-size "$ATLAS_EVAL_SIZE"

RESUME_ARGS=()
if [ -d checkpoints/atlas_qwen_lora/checkpoint-512 ]; then
  RESUME_ARGS=(--resume-from-checkpoint checkpoints/atlas_qwen_lora/checkpoint-512)
fi

python method/atlas_pipeline.py train \
  --epochs "$ATLAS_EPOCHS" \
  --batch-size "$ATLAS_BATCH_SIZE" \
  --grad-accum "$ATLAS_GRAD_ACCUM" \
  --max-length "$ATLAS_MAX_LENGTH" \
  --learning-rate "$ATLAS_LEARNING_RATE" \
  --eval-steps "$ATLAS_EVAL_STEPS" \
  --save-steps "$ATLAS_SAVE_STEPS" \
  "${RESUME_ARGS[@]}"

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

python method/atlas_pipeline.py generate \
  --adapter-path checkpoints/atlas_qwen_lora \
  --eval-file putnam_test.json \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/putnam_test.json

bash scripts/evaluate.sh \
  --method-minif2f predictions/atlas_qwen_lora/minif2f_test.json \
  --method-putnam predictions/atlas_qwen_lora/putnam_test.json
