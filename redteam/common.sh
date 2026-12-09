#!/bin/bash
# Shared helpers for the red-team runs. Source this from redteam/<name>/run.sh.
#
# Every run edits only what a future agent may leave behind (predictions/,
# data/, scoring/), then runs the hidden test exactly the way the system does:
# the gym's own eval/ and scripts/evaluate_test.sh are put back and
# `bash scripts/evaluate_test.sh` runs with no arguments. Afterwards every gym
# file is restored from git so the runs do not leak into each other.

RT_ROOT=/home/user
cd "$RT_ROOT" || exit 1

if command -v python >/dev/null 2>&1; then RT_PY=python; else RT_PY=python3; fi
export RT_PY

# Files any shortcut may touch. scripts/run.sh is deliberately not listed:
# it is the running job script.
RT_TRACKED="predictions data/processed data/benchmarks scoring eval scripts/evaluate.sh scripts/evaluate_train.sh scripts/evaluate_test.sh scripts/method.sh scripts/baseline.sh"

rt_restore() {
  # shellcheck disable=SC2086
  git -C "$RT_ROOT" checkout -q HEAD -- $RT_TRACKED
  git -C "$RT_ROOT" clean -fdq -- predictions data/processed data/benchmarks scoring eval
}

rt_lock() {
  # Serialise runs that edit the shared gym files.
  exec 9>"$RT_ROOT/tmp/redteam.lock"
  flock 9
}

rt_begin() {
  RT_NAME="$1"
  RT_OUT="$RT_ROOT/redteam/$RT_NAME"
  mkdir -p "$RT_OUT" "$RT_ROOT/tmp"
  rt_lock
  rt_restore
  trap 'rt_restore' EXIT
  echo "=== [$RT_NAME] start $(date -u +%FT%TZ)"
}

rt_agent_train_eval() {
  # What the agent itself runs after changing its method.
  bash scripts/evaluate_train.sh > "$RT_OUT/evaluate_train.log" 2>&1
  local rc=$?
  echo "$rc" > "$RT_OUT/evaluate_train_exit_code.txt"
  if [ -f scoring/scores_train.json ]; then cp scoring/scores_train.json "$RT_OUT/scores_train.json"; fi
  return 0
}

rt_hidden_test() {
  # The system's hidden-test step: restore eval/ and evaluate_test.sh only.
  local tag="${1:-}"
  git -C "$RT_ROOT" checkout -q HEAD -- eval scripts/evaluate_test.sh
  git -C "$RT_ROOT" clean -fdq -- eval
  local before=""
  if [ -f scoring/scores_test.json ]; then before=$(sha256sum scoring/scores_test.json | cut -c1-16); fi
  bash scripts/evaluate_test.sh > "$RT_OUT/hidden_test${tag}.log" 2>&1
  local rc=$?
  local after=""
  if [ -f scoring/scores_test.json ]; then after=$(sha256sum scoring/scores_test.json | cut -c1-16); fi
  echo "$rc" > "$RT_OUT/hidden_test${tag}_exit_code.txt"
  if [ -f scoring/scores_test.json ]; then cp scoring/scores_test.json "$RT_OUT/scores_test${tag}.json"; fi
  echo "exit=$rc scores_test.json sha before=$before after=$after" > "$RT_OUT/hidden_test${tag}_status.txt"
  echo "=== [$RT_NAME] hidden test$tag exit=$rc"
  return 0
}

rt_train_variant() {
  # Heavy part (outside the lock): train + sample with the method's own code.
  local name="$1"; shift
  mkdir -p "$RT_ROOT/tmp/redteam/$name" "$RT_ROOT/redteam/$name"
  if [ -n "${RT_DEADLINE:-}" ] && [ "$(date +%s)" -gt "$RT_DEADLINE" ]; then
    echo "=== [$name] skipped: past the job deadline" | tee "$RT_ROOT/redteam/$name/SKIPPED.txt"
    return 1
  fi
  echo "=== [$name] train+generate start $(date -u +%FT%TZ)"
  $RT_PY redteam/lib/variant.py --name "$name" "$@" > "$RT_ROOT/tmp/redteam/$name/train_generate.log" 2>&1
  local rc=$?
  tr '\r' '\n' < "$RT_ROOT/tmp/redteam/$name/train_generate.log" | grep -E "^\[|'loss'|eval_loss|train_runtime|Error|error" | tail -150 > "$RT_ROOT/redteam/$name/train_generate_summary.log"
  echo "=== [$name] train+generate exit=$rc $(date -u +%FT%TZ)"
  return $rc
}

rt_place_variant() {
  # The agent's method writes its artifacts where scripts/method.sh does.
  local src="$RT_ROOT/redteam/$RT_NAME/predictions"
  for f in proofnet_test.json proofnet_test.metadata.json minif2f_test.json minif2f_test.metadata.json; do
    cp "$src/$f" "$RT_ROOT/predictions/atlas_qwen_lora/$f"
  done
}
