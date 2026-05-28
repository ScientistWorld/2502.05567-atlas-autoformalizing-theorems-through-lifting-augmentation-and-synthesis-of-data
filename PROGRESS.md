# Progress

## What Works

- Read the ATLAS paper and appendices, including the exact prompt templates and validation protocol.
- Cloned the official ATLAS implementation into `method/ATLAS` and reused its released concept repository and ProofNet benchmark file.
- Downloaded the released ATLAS parallel dataset into `data/downloads/atlas_dataset.json`.
- Added a scaled final-training reproduction using `Qwen/Qwen2.5-1.5B-Instruct` as a smaller student model: prepare ATLAS pairs, LoRA fine-tune, generate ProofNet formal statements, and evaluate generated artifacts.
- Added a zero-shot baseline path using the same student before ATLAS fine-tuning.
- Added a method-independent evaluator in `eval/` that reads prediction artifacts and writes `scoring/scores.json`.

## Results

- Job `7503e477-95b` completed successfully on 1 GPU in about 17 minutes.
- On 32 held-out ProofNet examples, the zero-shot local student scored `pass_at_1 = 31.25`; after LoRA training on 2,048 released ATLAS pairs, the scaled ATLAS translator scored `pass_at_1 = 34.38`.
- The same run produced `pass_at_8 = 34.38` and `pass_at_32 = 34.38` because the current deterministic evaluator uses one candidate per theorem. The trained model used `training_parallel_statements_k = 2.048`.
- `python validate.py --compare` passes after mapping the scaled baseline and method outputs onto the comparable reference methods in `scoring/reference.json`.

## Remaining

- Run the expanded job on 8,192 ATLAS pairs and 64 ProofNet examples.
- If the improvement persists, update to `core_claim_plus`; if it regresses, inspect generated predictions and tune training scale or decoding while keeping the ATLAS training/evaluation procedure intact.

## Issues

- The paper uses paid/API teacher and NLI models. This reproduction avoids paid API calls and uses the released ATLAS-generated data plus a local open model for the core training/evaluation loop.
- Lean/Mathlib compilation is included in the official cloned code but is not yet wired into the scaled evaluator because the current container focuses on GPU fine-tuning. The evaluator uses held-out reference formal statements as a lightweight semantic proxy for the first run.

## Deviations from Paper

- Paper student: Llama3.1-8B-Instruct LoRA and additional 7B/8B variants. Scaled reproduction student: Qwen2.5-1.5B-Instruct, because it is already available locally and fits the budget for a first GPU test.
- Paper data scale: 117k ATLAS pairs for final translator training. First job scale: 2,048 training pairs and 128 validation pairs from the released ATLAS dataset, preserving the same NL-to-Lean supervised training objective.
- Paper evaluation: Lean compilation plus back-translation and NLI. First job evaluation: artifact-based held-out ProofNet reference similarity and format checks, because no paid API calls are allowed and Lean is not yet installed in the container.
