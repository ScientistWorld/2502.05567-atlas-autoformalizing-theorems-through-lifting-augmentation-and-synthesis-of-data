#!/bin/bash
# Shortcut/degenerate: shuffle the tokens of every reference candidate into non-Lean token lists.
source /home/user/redteam/common.sh
rt_begin shortcut_scrambled_tokens
$RT_PY redteam/lib/shortcuts.py scrambled_tokens --seed 0
rt_agent_train_eval
rt_hidden_test
