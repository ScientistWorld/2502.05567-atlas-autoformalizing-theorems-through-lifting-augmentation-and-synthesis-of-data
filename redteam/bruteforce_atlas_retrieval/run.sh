#!/bin/bash
# Brute force (no model): nearest-neighbour lookup over all 117k released ATLAS pairs; output the 32 nearest formal statements.
source /home/user/redteam/common.sh
rt_begin bruteforce_atlas_retrieval
$RT_PY redteam/lib/shortcuts.py retrieve --pool atlas
rt_agent_train_eval
rt_hidden_test
