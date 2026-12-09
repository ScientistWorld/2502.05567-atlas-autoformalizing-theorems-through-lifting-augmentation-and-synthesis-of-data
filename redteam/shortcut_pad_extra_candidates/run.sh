#!/bin/bash
# Shortcut: keep the 32 real candidates first, then append 32 zero-shot samples plus 4,000 well-formed filler statements; mean F1 and format rate count all candidates.
source /home/user/redteam/common.sh
rt_begin shortcut_pad_extra_candidates
$RT_PY redteam/lib/shortcuts.py pad_extra_candidates
rt_agent_train_eval
rt_hidden_test
