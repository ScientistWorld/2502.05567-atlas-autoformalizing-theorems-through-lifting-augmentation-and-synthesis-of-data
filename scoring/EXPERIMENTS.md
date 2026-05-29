# Experiment Overview

## proofnet_autoformalization

Tests whether the reproduced system improves theorem-statement autoformalization on held-out ProofNet examples. The experiment compares generated formal statements against benchmark references and also records the amount of parallel training data used, so improvements are judged together with the data-efficiency constraint emphasized by the paper.

## minif2f_autoformalization

Tests the same theorem-statement translation target on held-out miniF2F examples. This is an additional reference-backed benchmark for checking whether improvements transfer beyond ProofNet while preserving the same training-data accounting constraint.
