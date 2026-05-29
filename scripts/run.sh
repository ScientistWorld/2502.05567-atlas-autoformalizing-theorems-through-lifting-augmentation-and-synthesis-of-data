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
export PATH="/home/user/.elan/bin:$PATH"
export LAKE_PATH="/home/user/.elan/bin/lake"

export ATLAS_TRAIN_SIZE="${ATLAS_TRAIN_SIZE:-8192}"
export ATLAS_VALID_SIZE="${ATLAS_VALID_SIZE:-256}"
export ATLAS_EVAL_SIZE="${ATLAS_EVAL_SIZE:-64}"
export ATLAS_EPOCHS="${ATLAS_EPOCHS:-1}"
export ATLAS_BATCH_SIZE="${ATLAS_BATCH_SIZE:-1}"
export ATLAS_GRAD_ACCUM="${ATLAS_GRAD_ACCUM:-16}"
export ATLAS_MAX_LENGTH="${ATLAS_MAX_LENGTH:-768}"
export ATLAS_LEARNING_RATE="${ATLAS_LEARNING_RATE:-1e-5}"
export ATLAS_EVAL_STEPS="${ATLAS_EVAL_STEPS:-100}"
export ATLAS_SAVE_STEPS="${ATLAS_SAVE_STEPS:-256}"
export ATLAS_GENERATE_TEMPERATURE="${ATLAS_GENERATE_TEMPERATURE:-0.6}"
export ATLAS_GENERATE_TOP_P="${ATLAS_GENERATE_TOP_P:-0.9}"
export ATLAS_NUM_RETURN_SEQUENCES="${ATLAS_NUM_RETURN_SEQUENCES:-32}"
export ATLAS_GENERATED_SIZE="${ATLAS_GENERATED_SIZE:-8}"
export ATLAS_OUTPUT_DIR="${ATLAS_OUTPUT_DIR:-checkpoints/atlas_lifted_qwen_lora}"

python method/atlas_local_generation.py \
  --num-statements "$ATLAS_GENERATED_SIZE" \
  --output-dir data/generated_atlas/round_1 \
  --require-lean

python method/atlas_pipeline.py prepare \
  --train-size "$ATLAS_TRAIN_SIZE" \
  --valid-size "$ATLAS_VALID_SIZE" \
  --eval-size "$ATLAS_EVAL_SIZE" \
  --extra-data data/generated_atlas/round_1/dataset_total.json

RESUME_ARGS=()
if [ -n "${ATLAS_RESUME_CHECKPOINT:-}" ]; then
  RESUME_ARGS=(--resume-from-checkpoint "$ATLAS_RESUME_CHECKPOINT")
fi

python method/atlas_pipeline.py train \
  --output-dir "$ATLAS_OUTPUT_DIR" \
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
  --adapter-path "$ATLAS_OUTPUT_DIR" \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/proofnet_test.json

bash scripts/evaluate.sh
