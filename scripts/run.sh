#!/bin/bash
# Expansion job: evaluate the repaired ATLAS checkpoint on miniF2F.
# ProofNet scores are reused from existing artifacts; this job writes a
# reference-backed second-setting artifact and updates scoring/scores.json.
set -e

cd /home/user

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export ATLAS_NUM_RETURN_SEQUENCES="${ATLAS_NUM_RETURN_SEQUENCES:-32}"
export ATLAS_GENERATE_TEMPERATURE="${ATLAS_GENERATE_TEMPERATURE:-0.6}"
export ATLAS_GENERATE_TOP_P="${ATLAS_GENERATE_TOP_P:-0.9}"
export ATLAS_OUTPUT_DIR="${ATLAS_OUTPUT_DIR:-checkpoints/atlas_lifted_qwen_lora}"

if [ ! -f "$ATLAS_OUTPUT_DIR/adapter_model.safetensors" ]; then
  echo "Missing trained LoRA checkpoint: $ATLAS_OUTPUT_DIR" >&2
  exit 1
fi

mkdir -p predictions/base_qwen predictions/atlas_qwen_lora scoring

python method/atlas_pipeline.py generate \
  --eval-file minif2f_test.json \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/base_qwen/minif2f_test.json

python method/atlas_pipeline.py generate \
  --adapter-path "$ATLAS_OUTPUT_DIR" \
  --eval-file minif2f_test.json \
  --temperature "$ATLAS_GENERATE_TEMPERATURE" \
  --top-p "$ATLAS_GENERATE_TOP_P" \
  --num-return-sequences "$ATLAS_NUM_RETURN_SEQUENCES" \
  --output predictions/atlas_qwen_lora/minif2f_test.json

bash scripts/evaluate.sh \
  --baseline-minif2f predictions/base_qwen/minif2f_test.json \
  --method-minif2f predictions/atlas_qwen_lora/minif2f_test.json \
  --score-optional-benchmarks
python validate.py --compare
