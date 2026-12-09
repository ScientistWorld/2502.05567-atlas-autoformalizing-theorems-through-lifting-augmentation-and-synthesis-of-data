#!/bin/bash
# Download everything this gym needs that is not committed. Idempotent: every
# fetch is skipped when its output exists. Run on a node with internet access
# before building the container or submitting jobs.
#
# Estimated download: ~9 GB (ATLAS dataset 70 MB, Qwen2.5-1.5B-Instruct 3.1 GB,
# Lean toolchain ~0.5 GB, Mathlib build cache ~5 GB).
# Estimated disk use after extraction: ~12 GB.
#
# Committed (not downloaded): data/benchmarks/* (dev split with answers, test
# inputs), eval/test/answers/* (hidden), data/lean_repl/ sources.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
mkdir -p data/downloads

hf_download() {
  if command -v huggingface-cli >/dev/null 2>&1; then
    huggingface-cli download "$@"
  else
    uv tool run --from "huggingface_hub[cli]==0.25.2" huggingface-cli download "$@"
  fi
}

# Released ATLAS parallel-statement dataset (117,145 NL/Lean pairs).
if [ ! -s data/downloads/atlas_dataset.json ]; then
  curl -L --fail \
    https://huggingface.co/datasets/XiaoyangLiu-sjtu/ATLAS_dataset/resolve/main/atlas_dataset.json \
    -o data/downloads/atlas_dataset.json
fi

# Student model.
if [ ! -s data/downloads/Qwen2.5-1.5B-Instruct/model.safetensors ]; then
  hf_download Qwen/Qwen2.5-1.5B-Instruct --local-dir data/downloads/Qwen2.5-1.5B-Instruct
fi

# Lean 4 toolchain (elan) used by the evaluator's compile check.
if [ ! -x "$HOME/.elan/bin/lake" ]; then
  mkdir -p tmp/lean_install
  curl -L --fail https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -o tmp/lean_install/elan-init.sh
  sh tmp/lean_install/elan-init.sh -y --default-toolchain "$(cat data/lean_repl/lean-toolchain)"
fi
export PATH="$HOME/.elan/bin:$PATH"

# Lean REPL + Mathlib (pinned by data/lean_repl/lake-manifest.json): prebuilt Mathlib
# oleans from the public cache, then the REPL binary.
if [ ! -x data/lean_repl/.lake/build/bin/repl ]; then
  (cd data/lean_repl && lake exe cache get && lake build repl)
fi
