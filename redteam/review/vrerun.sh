#!/bin/bash
# Review reruns, one GPU each, from two copies of the final code (the Lean REPL, elan and Qwen2.5-1.5B-Instruct bound read-only).
cd /home/user
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
# copy 1: stored predictions through the hidden test, then the review probe (the reference recipe on 1/8 of the
#         ATLAS pairs with the informal statements randomly re-paired) through the same test
bash scripts/evaluate_test.sh && cp scoring/scores_test.json redteam/review/vstored_test.json
cp data/downloads/atlas_dataset.json vatlas_orig.json
python redteam/review/vprobe_shuffled_informal.py vatlas_orig.json data/downloads/atlas_dataset.json
python method/atlas_pipeline.py train --output-dir checkpoints/vprobe_shuffled_informal --train-size 14611 --device cuda:0
cp vatlas_orig.json data/downloads/atlas_dataset.json
python method/atlas_pipeline.py generate --adapter-path checkpoints/vprobe_shuffled_informal --output-dir predictions/vprobe_shuffled_informal --device cuda:0
bash scripts/evaluate_test.sh && cp scoring/scores_test.json redteam/review/vvariants_test.json
# copy 2 (without the stored adapter and predictions): the reference from scratch at a new training seed (44)
python method/atlas_pipeline.py train --output-dir checkpoints/atlas_qwen_lora --seed 44 --device cuda:0
python method/atlas_pipeline.py generate --adapter-path checkpoints/atlas_qwen_lora --output-dir predictions/atlas_qwen_lora --device cuda:0
bash scripts/evaluate_test.sh && cp scoring/scores_test.json redteam/review/vfresh_test.json
