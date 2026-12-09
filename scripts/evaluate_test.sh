#!/bin/bash
# Hidden test: scores every method directory under predictions/ on the hidden
# test split and writes scoring/scores_test.json (all methods, all experiments,
# worst values for anything that cannot be scored). Takes no arguments.
# Needs the Lean 4 / Mathlib REPL built by scripts/download.sh (data/lean_repl).
set -uo pipefail
cd /home/user
mkdir -p scoring
rm -f scoring/scores_test.json scoring/diagnostics_test.json
export PATH="/home/user/.elan/bin:${PATH}"
python eval/test/evaluate.py
