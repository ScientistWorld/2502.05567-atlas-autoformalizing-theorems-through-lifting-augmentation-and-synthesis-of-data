#!/bin/bash
# Reproduce the gym's reference runs end to end from scratch on one GPU (~4 h on an
# H100): zero-shot baseline sampling, the ATLAS Translator recipe (LoRA on the 117k
# released ATLAS pairs, 3 epochs, batch 128, lr 1e-5 cosine) and its sampling, then the
# dev-split and hidden-test scores. The hardening study that produced HARDENING.md is
# hardening/run_job.sh (GPU work, 2 GPUs) followed by hardening/score_all.sh (scoring).
set -e
cd /home/user
export ATLAS_FRESH=1
bash scripts/reproduce.sh
