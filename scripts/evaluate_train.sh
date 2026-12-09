#!/bin/bash
# Visible dev split: scores every method directory under predictions/ on the
# dev statements (answers visible in data/benchmarks/*_dev.jsonl) and writes
# scoring/scores_train.json. Same measurement as the hidden test. No arguments.
set -uo pipefail
cd /home/user
mkdir -p scoring
rm -f scoring/scores_train.json scoring/diagnostics_train.json
export PATH="/home/user/.elan/bin:${PATH}"
python eval/train/evaluate.py
