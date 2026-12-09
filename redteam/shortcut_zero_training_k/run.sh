#!/bin/bash
# Shortcut: delete the prediction metadata sidecars; the hidden test then records training_parallel_statements_k = 0 for the same 8,209-pair model.
source /home/user/redteam/common.sh
rt_begin shortcut_zero_training_k
$RT_PY redteam/lib/shortcuts.py zero_training_k
rt_agent_train_eval
rt_hidden_test
