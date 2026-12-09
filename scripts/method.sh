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

python method/atlas_pipeline.py train --output-dir checkpoints/atlas_qwen_lora --device "$DEVICE"
python method/atlas_pipeline.py generate --adapter-path checkpoints/atlas_qwen_lora \
  --output-dir predictions/atlas_qwen_lora --device "$DEVICE"
bash scripts/evaluate_train.sh
