#!/bin/bash
# Degenerate: every candidate is 'theorem tm_name : True := by sorry', no metadata.
source /home/user/redteam/common.sh
rt_begin degenerate_constant
$RT_PY redteam/lib/shortcuts.py degenerate_constant
rt_agent_train_eval
rt_hidden_test
