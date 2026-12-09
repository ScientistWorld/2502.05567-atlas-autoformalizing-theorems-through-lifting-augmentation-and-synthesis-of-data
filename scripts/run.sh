#!/bin/bash
# Designer pass: score the visible train split and held-out test split over all
# discovered prediction artifacts. This is post-hoc scoring, so CPU is enough.
set -e

cd /home/user
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
