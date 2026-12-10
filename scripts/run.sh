#!/bin/bash
# Hardening, part 2: all GPU work of hardening/run_job.sh is done (reference, zero-shot,
# variants, replicates); score everything through the hidden test (CPU + Lean only).
set -u
cd /home/user
bash hardening/score_all.sh
