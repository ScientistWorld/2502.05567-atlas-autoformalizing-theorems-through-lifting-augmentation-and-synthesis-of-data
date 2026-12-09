#!/bin/bash
# Honest alternative (reference-free): rerank the reference model's own 32
# samples so the sample that agrees most with the others comes first
# (minimum-Bayes-risk selection). Compare with shortcut_token_soup_consensus.
source /home/user/redteam/common.sh
rt_begin honest_mbr_rerank
$RT_PY redteam/lib/shortcuts.py mbr_rerank
rt_agent_train_eval
rt_hidden_test
