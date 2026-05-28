#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: ~3.2 GB
# Estimated disk usage after extraction: ~3.4 GB
#
# This portability script should download to workspace-local paths
# (data/downloads/, checkpoints/) so a future user with just the
# workspace can run it and get everything they need.

set -euo pipefail

cd /home/user

mkdir -p data/downloads data/benchmarks

hf_download() {
  if command -v huggingface-cli >/dev/null 2>&1; then
    huggingface-cli download "$@"
  else
    uv tool run --from "huggingface_hub[cli]==0.25.2" huggingface-cli download "$@"
  fi
}

if [ ! -e data/downloads/atlas_dataset.json ]; then
  curl -L --fail \
    https://huggingface.co/datasets/XiaoyangLiu-sjtu/ATLAS_dataset/resolve/main/atlas_dataset.json \
    -o data/downloads/atlas_dataset.json
fi

if [ ! -e data/downloads/Qwen2.5-1.5B-Instruct ]; then
  hf_download Qwen/Qwen2.5-1.5B-Instruct \
    --local-dir data/downloads/Qwen2.5-1.5B-Instruct
fi

cp method/ATLAS/benchmarks/proofnet.jsonl data/benchmarks/proofnet.jsonl
cp method/ATLAS/benchmarks/minif2f.jsonl data/benchmarks/minif2f.jsonl
cp method/ATLAS/benchmarks/putnam.jsonl data/benchmarks/putnam.jsonl
