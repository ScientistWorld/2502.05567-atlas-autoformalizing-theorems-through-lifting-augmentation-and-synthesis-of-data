#!/bin/bash
# Visible train-slice evaluator. Reads method prediction artifacts and writes
# scoring/scores_train.json; it does not import from method/ or run inference.

set -e

cd /home/user

mkdir -p scoring

python eval/train/evaluate.py "$@"
