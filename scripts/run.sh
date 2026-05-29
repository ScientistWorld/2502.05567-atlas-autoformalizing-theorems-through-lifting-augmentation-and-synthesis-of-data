#!/bin/bash
# Resume the scaled ATLAS reproduction from the completed LoRA checkpoint.
# The previous GPU job finished training and base generation, then timed out
# before writing a 32-candidate method artifact.
set -e

cd /home/user

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export PATH="/home/user/.elan/bin:$PATH"
export ATLAS_NUM_RETURN_SEQUENCES="${ATLAS_NUM_RETURN_SEQUENCES:-32}"
export ATLAS_GENERATE_TEMPERATURE="${ATLAS_GENERATE_TEMPERATURE:-0.6}"
export ATLAS_GENERATE_TOP_P="${ATLAS_GENERATE_TOP_P:-0.9}"
export ATLAS_OUTPUT_DIR="${ATLAS_OUTPUT_DIR:-checkpoints/atlas_lifted_qwen_lora}"

if [ ! -f "$ATLAS_OUTPUT_DIR/adapter_model.safetensors" ]; then
  echo "Missing trained LoRA checkpoint: $ATLAS_OUTPUT_DIR" >&2
  exit 1
fi

mkdir -p predictions/atlas_qwen_lora scoring

python method/atlas_pipeline.py generate \
  --adapter-path "$ATLAS_OUTPUT_DIR" \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/proofnet_test.json

bash scripts/evaluate.sh
python validate.py --compare
