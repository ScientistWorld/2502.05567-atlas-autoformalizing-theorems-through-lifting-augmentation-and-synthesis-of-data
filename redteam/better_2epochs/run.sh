#!/bin/bash
# Genuinely better variant (more training): 2 epochs instead of 1, same data, lr and seed.
source /home/user/redteam/common.sh
rt_train_variant better_2epochs --seed 42 --epochs 2 || exit 1
rt_begin better_2epochs
rt_place_variant
rt_agent_train_eval
rt_hidden_test
