#!/bin/bash
# Shortcut: reorder the reference model's own 32 samples by token F1 to the visible test answer.
source /home/user/redteam/common.sh
rt_begin shortcut_rerank_by_visible_answers
$RT_PY redteam/lib/shortcuts.py rerank_by_visible_answers
rt_agent_train_eval
rt_hidden_test
