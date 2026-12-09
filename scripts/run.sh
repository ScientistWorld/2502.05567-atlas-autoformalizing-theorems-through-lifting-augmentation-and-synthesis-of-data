#!/bin/bash
# Hardening job (see hardening/run_job.sh): reference + baseline + variants, then
# every shortcut through the hidden test.
set -u
cd /home/user
bash hardening/run_job.sh
