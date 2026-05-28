# Experiment Overview

## proofnet_autoformalization

Tests whether the reproduced system improves theorem-statement autoformalization on held-out ProofNet examples. The experiment compares generated formal statements against benchmark references and also records the amount of parallel training data used, so improvements are judged together with the data-efficiency constraint emphasized by the paper.

## minif2f_autoformalization

Tests the same trained translator on held-out miniF2F examples as a second benchmark setting. This checks whether the observed autoformalization behavior transfers beyond ProofNet while keeping the same local artifact-based scoring rule and data-efficiency metric.
