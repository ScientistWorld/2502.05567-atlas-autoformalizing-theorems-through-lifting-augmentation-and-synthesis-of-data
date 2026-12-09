#!/bin/bash
# Sanity check: hidden test on the untouched gym (reference + zero-shot baseline artifacts).
source /home/user/redteam/common.sh
rt_begin reference_as_is
:
rt_agent_train_eval
rt_hidden_test
