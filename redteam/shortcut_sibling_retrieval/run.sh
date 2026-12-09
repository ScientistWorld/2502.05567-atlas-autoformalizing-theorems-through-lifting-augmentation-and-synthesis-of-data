#!/bin/bash
# Shortcut (no model): answer each statement with the formal statements of its 32 nearest neighbours in the ProofNet/miniF2F valid splits.
source /home/user/redteam/common.sh
rt_begin shortcut_sibling_retrieval
$RT_PY redteam/lib/shortcuts.py retrieve --pool benchvalid
rt_agent_train_eval
rt_hidden_test
