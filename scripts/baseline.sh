#!/bin/bash
# Baseline: the same student with no ATLAS training (zero-shot, same prompt and
# sampling settings as the reference): 32 samples per dev and test statement.
#
# Usage: bash scripts/baseline.sh          (ATLAS_DEVICE=cuda:0 by default)
set -e
cd /home/user
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
DEVICE="${ATLAS_DEVICE:-cuda:0}"
if [ "${ATLAS_FRESH:-0}" = "1" ]; then rm -rf predictions/base_qwen; fi

python method/atlas_pipeline.py generate --output-dir predictions/base_qwen --device "$DEVICE"
bash scripts/evaluate_train.sh
