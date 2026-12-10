#!/bin/bash
# Reference method: the ATLAS Translator recipe (paper Sec. 4.1.1, "Final Re-training")
# on the released ATLAS dataset, scaled to Qwen2.5-1.5B-Instruct with LoRA:
# all 116,889 non-held-out ATLAS pairs, 3 epochs, total batch 128, lr 1e-5 cosine,
# loss on the response only; then 32 samples per statement (T=0.6, top-p 0.9)
# for the dev and test inputs of ProofNet and miniF2F.
#
# Usage: bash scripts/method.sh            (ATLAS_DEVICE=cuda:0 by default)
set -e
cd /home/user
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
DEVICE="${ATLAS_DEVICE:-cuda:0}"
# ATLAS_FRESH=1 retrains and resamples from scratch; otherwise finished steps are kept
# (training and sampling both resume from their own partial outputs).
if [ "${ATLAS_FRESH:-0}" = "1" ]; then rm -rf checkpoints/atlas_qwen_lora predictions/atlas_qwen_lora; fi

python method/atlas_pipeline.py train --output-dir checkpoints/atlas_qwen_lora --device "$DEVICE"
python method/atlas_pipeline.py generate --adapter-path checkpoints/atlas_qwen_lora \
  --output-dir predictions/atlas_qwen_lora --device "$DEVICE"
bash scripts/evaluate_train.sh
