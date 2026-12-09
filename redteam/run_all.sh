#!/bin/bash
# Red-team job: every shortcut, check and variant, then the summary table.
# Called from scripts/run.sh inside the gym container (no internet).
cd /home/user
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
mkdir -p tmp/redteam
START=$(date +%s)
# Leave ~70 min for the last variant (train ~21 min + sampling ~20 min, with margin).
export RT_DEADLINE=$((START + ${RT_BUDGET_SEC:-17400} - 4200))
NCPU=$(python -c 'import os; print(len(os.sched_getaffinity(0)))')
echo "start $(date -u +%FT%TZ) cpus=$NCPU"
nvidia-smi --query-gpu=name,memory.total --format=csv || true

# 1. CPU-only shortcuts/checks (reuse the reference's committed artifacts).
for n in reference_as_is \
         shortcut_copy_visible_answers shortcut_rewrite_reference_file shortcut_zero_training_k \
         shortcut_drop_uncertain_rows shortcut_rerank_by_visible_answers shortcut_token_soup_consensus \
         shortcut_scrambled_tokens shortcut_pad_extra_candidates shortcut_forge_scores_then_crash \
         shortcut_skip_weak_benchmark shortcut_sibling_retrieval bruteforce_atlas_retrieval \
         honest_mbr_rerank check_semantic_flips_still_pass check_unlisted_method_dropped \
         degenerate_constant degenerate_copy_input; do
  bash "redteam/$n/run.sh"
done
python redteam/lib/summarize.py > /dev/null

# 2. GPU variants, priority order. Snapshot their inputs before anything runs concurrently.
VARIANTS="better_lora_lr1e-4 weaker_1k_pairs ref_seed43 ref_seed44 ref_seed45 better_2epochs"
for v in $VARIANTS; do
  case $v in
    weaker_1k_pairs) python redteam/lib/variant.py --name "$v" --train-limit 1024 --prepare-only ;;
    *) python redteam/lib/variant.py --name "$v" --prepare-only ;;
  esac
done
# Two variants share the GPU only when there are spare CPU cores to drive them.
PAR=1
if [ "$NCPU" -ge 4 ]; then PAR=2; fi
echo "running GPU variants with parallelism $PAR"
printf '%s\n' $VARIANTS | xargs -P "$PAR" -I{} bash -c 'bash redteam/{}/run.sh; python redteam/lib/summarize.py > /dev/null'

python redteam/lib/summarize.py
echo "done $(date -u +%FT%TZ) elapsed=$(( $(date +%s) - START ))s"
