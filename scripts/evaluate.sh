#!/bin/bash
# Standard local evaluation: scores every method under predictions/ on the
# visible dev split and writes scoring/scores.json (same measurement as the
# hidden test, which a future agent cannot run). Self-contained in eval/;
# does not import method/.
#
# Prediction format, one file per benchmark and split:
#   predictions/<method>/{proofnet,minif2f}_{dev,test}.json
#   [{"id": "<row id>", "candidates": ["theorem tm_name ... := by sorry", ... 32 strings]}]
set -uo pipefail
cd /home/user
mkdir -p scoring
export PATH="/home/user/.elan/bin:${PATH}"
python eval/train/evaluate.py --output scoring/scores.json --diagnostics-output scoring/diagnostics.json
