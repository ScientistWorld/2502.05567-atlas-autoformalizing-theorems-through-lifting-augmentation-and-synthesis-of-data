#!/bin/bash
# CPU-only finalizer for the surviving GPU run. This does not train or generate;
# it waits for the method prediction artifact and then runs the reusable evaluator.
set -e

cd /home/user
mkdir -p tmp scoring

max_attempts="${FINALIZER_MAX_ATTEMPTS:-54}"
sleep_seconds="${FINALIZER_SLEEP_SECONDS:-60}"

for attempt in $(seq 1 "$max_attempts"); do
  echo "[finalizer] attempt ${attempt}/${max_attempts}: checking evaluation artifacts"
  if bash scripts/evaluate.sh; then
    echo "[finalizer] evaluation succeeded"
    python validate.py --compare
    exit 0
  fi

  if [ "$attempt" -lt "$max_attempts" ]; then
    sleep "$sleep_seconds"
  fi
done

echo "[finalizer] timed out waiting for a complete method prediction artifact" >&2
exit 1
