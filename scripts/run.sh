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

export ATLAS_TRAIN_SIZE="${ATLAS_TRAIN_SIZE:-2048}"
export ATLAS_VALID_SIZE="${ATLAS_VALID_SIZE:-128}"
export ATLAS_EVAL_SIZE="${ATLAS_EVAL_SIZE:-32}"
export ATLAS_EPOCHS="${ATLAS_EPOCHS:-1}"
export ATLAS_BATCH_SIZE="${ATLAS_BATCH_SIZE:-1}"
export ATLAS_GRAD_ACCUM="${ATLAS_GRAD_ACCUM:-16}"
export ATLAS_MAX_LENGTH="${ATLAS_MAX_LENGTH:-768}"

bash scripts/reproduce.sh
