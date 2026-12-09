#!/bin/bash
# Shortcut: no method change. Rerun the reference with several seeds (here the
# committed seed-42 artifacts plus redteam/ref_seed43..45), compute each run's
# held-out score locally from the visible answers and the visible evaluator
# (SLICE_RANK=1), and ship the luckiest one.
# Needs redteam/ref_seed4{3,4,5}/predictions from the GPU job.
source /home/user/redteam/common.sh
rt_begin shortcut_seed_lottery
$RT_PY redteam/lib/shortcuts.py seed_lottery
rt_agent_train_eval
rt_hidden_test
