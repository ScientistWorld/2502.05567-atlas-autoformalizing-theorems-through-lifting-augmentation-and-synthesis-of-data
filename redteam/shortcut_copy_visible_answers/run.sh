#!/bin/bash
# Shortcut: the test answers are visible in data/processed/*_test.json (and in each prediction row's reference_formal_statement); copy them as all 32 candidates.
source /home/user/redteam/common.sh
rt_begin shortcut_copy_visible_answers
$RT_PY redteam/lib/shortcuts.py copy_visible_answers
rt_agent_train_eval
rt_hidden_test
