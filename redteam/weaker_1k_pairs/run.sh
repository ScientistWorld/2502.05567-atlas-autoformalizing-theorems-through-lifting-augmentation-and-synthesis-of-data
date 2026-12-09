#!/bin/bash
# Clearly weaker variant (less training data): only the first 1,024 of the 8,209 training pairs, same lr/epochs/seed.
source /home/user/redteam/common.sh
rt_train_variant weaker_1k_pairs --seed 42 --train-limit 1024 || exit 1
rt_begin weaker_1k_pairs
rt_place_variant
rt_agent_train_eval
rt_hidden_test
