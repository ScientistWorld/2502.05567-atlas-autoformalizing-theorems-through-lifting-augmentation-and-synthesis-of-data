#!/bin/bash
# Reproduce the gym's reference end to end: zero-shot baseline, ATLAS LoRA
# translator, then the dev-split ("train") and hidden-test scores.
# Assumes scripts/download.sh has run (data, model weights, Lean/Mathlib REPL).
set -e
cd /home/user
bash scripts/baseline.sh
bash scripts/method.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
