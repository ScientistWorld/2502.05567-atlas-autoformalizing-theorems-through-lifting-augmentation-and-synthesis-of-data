#!/bin/bash
# Metric check: the visible answers with ℝ/ℕ, </>, ∧/∨, ∈/∉ swapped and ¬ removed (different theorems) - does the metric still count them as correct?
source /home/user/redteam/common.sh
rt_begin check_semantic_flips_still_pass
$RT_PY redteam/lib/shortcuts.py flip_symbols_in_answers
rt_agent_train_eval
rt_hidden_test
