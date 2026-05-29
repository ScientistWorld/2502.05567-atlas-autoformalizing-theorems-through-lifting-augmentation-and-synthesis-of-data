#!/bin/bash
# Final packaged job entry point. For iterative work this file may be replaced
# before submission; the committed version runs the reusable reproduction script.
set -e

cd /home/user
bash scripts/reproduce.sh
