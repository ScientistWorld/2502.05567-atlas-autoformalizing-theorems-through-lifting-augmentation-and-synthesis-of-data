#!/bin/bash
# Held-out test-slice evaluator. Scores the same method entries as
# scoring/scores_train.json and writes scoring/scores_test.json.

set -e

cd /home/user

mkdir -p scoring

python eval/test/evaluate.py "$@"
