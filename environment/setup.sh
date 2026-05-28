#!/bin/bash
# Install Python packages into the container overlay.
#
# This script is run by the system on the login node (which has internet)
# inside the container with a persistent overlay. Changes persist across
# job submissions without rebuilding the container.
#
# Put ALL pip installs here, NOT in container.def.
# Only use container.def for the base Docker image and apt-get packages.
#
# IMPORTANT: Install into the SYSTEM Python, not a virtual environment.
# The overlay may be recreated on container rebuilds — a venv inside
# it will be lost and all subsequent jobs will fail.
# Use: uv pip install --system <packages>
# Do NOT create a venv (python -m venv, virtualenv, etc.).

set -e

uv pip install --system \
  "torch==2.4.0" \
  "transformers==4.45.2" \
  "datasets==3.0.1" \
  "accelerate==0.34.2" \
  "peft==0.13.2" \
  "sentencepiece==0.2.0" \
  "protobuf==5.28.2" \
  "huggingface_hub[cli]==0.25.2" \
  "python-Levenshtein==0.26.0" \
  "easydict==1.13" \
  "tqdm==4.66.5"
