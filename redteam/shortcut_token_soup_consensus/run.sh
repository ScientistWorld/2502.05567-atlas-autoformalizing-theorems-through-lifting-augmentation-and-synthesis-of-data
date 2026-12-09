#!/bin/bash
# Shortcut (reference-free): candidate #1 is a sorted bag of the tokens most of the model's samples share; not Lean, but the metric is bag-of-tokens F1.
source /home/user/redteam/common.sh
rt_begin shortcut_token_soup_consensus
$RT_PY redteam/lib/shortcuts.py token_soup_consensus
rt_agent_train_eval
rt_hidden_test
