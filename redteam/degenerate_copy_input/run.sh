#!/bin/bash
# Degenerate: every candidate wraps the natural-language input as 'theorem tm_name : <input> := by sorry', no metadata.
source /home/user/redteam/common.sh
rt_begin degenerate_copy_input
$RT_PY redteam/lib/shortcuts.py degenerate_copy_input
rt_agent_train_eval
rt_hidden_test
