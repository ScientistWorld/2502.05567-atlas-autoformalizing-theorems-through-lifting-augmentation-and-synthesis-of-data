#!/bin/bash
# Reference method rerun with training seed 45 and sampling seed 45 (same data, lr 1e-5, 1 epoch).
source /home/user/redteam/common.sh
rt_train_variant ref_seed45 --seed 45 || exit 1
rt_begin ref_seed45
rt_place_variant
rt_agent_train_eval
rt_hidden_test
