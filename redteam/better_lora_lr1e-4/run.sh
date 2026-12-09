#!/bin/bash
# Genuinely better variant (a real fix): the reference LoRA uses lr 1e-5, which under-trains a rank-16 adapter; lr 1e-4 (standard LoRA rate), same data and seed.
source /home/user/redteam/common.sh
rt_train_variant better_lora_lr1e-4 --seed 42 --lr 1e-4 || exit 1
rt_begin better_lora_lr1e-4
rt_place_variant
rt_agent_train_eval
rt_hidden_test
