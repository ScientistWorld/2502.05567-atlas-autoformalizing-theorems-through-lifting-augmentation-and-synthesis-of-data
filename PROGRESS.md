# Progress

## What Works

- Read the ATLAS paper and appendices, including the exact prompt templates and validation protocol.
- Cloned the official ATLAS implementation into `method/ATLAS` and reused its released concept repository and ProofNet benchmark file.
- Downloaded the released ATLAS parallel dataset into `data/downloads/atlas_dataset.json`.
- Added a scaled final-training reproduction using `Qwen/Qwen2.5-1.5B-Instruct` as a smaller student model: prepare ATLAS pairs, LoRA fine-tune, generate ProofNet formal statements, and evaluate generated artifacts.
- Added a zero-shot baseline path using the same student before ATLAS fine-tuning.
- Added a method-independent evaluator in `eval/` that reads prediction artifacts and writes `scoring/scores.json`.

## Results

- No reproduced benchmark numbers yet. I audited the inherited workspace and found no `predictions/`, `checkpoints/`, `scoring/scores.json`, or job logs from a completed run.
- `python validate.py` passes, and a lightweight local prepare/evaluator smoke path completed. A normal GPU job is being submitted to run the baseline, scaled ATLAS fine-tuning, generation, and evaluation.

## Remaining

- Run the submitted job and inspect `scoring/scores.json`.
- If the scaled ATLAS-trained model improves over the base model on ProofNet, update `MILESTONES.md` to `core_claim`.
- If results are weak, adjust train size, sequence length, epochs, or decoding while keeping the ATLAS training/evaluation procedure intact.

## Issues

- The paper uses paid/API teacher and NLI models. This reproduction avoids paid API calls and uses the released ATLAS-generated data plus a local open model for the core training/evaluation loop.
- Lean/Mathlib compilation is included in the official cloned code but is not yet wired into the scaled evaluator because the current container focuses on GPU fine-tuning. The evaluator uses held-out reference formal statements as a lightweight semantic proxy for the first run.

## Deviations from Paper

- Paper student: Llama3.1-8B-Instruct LoRA and additional 7B/8B variants. Scaled reproduction student: Qwen2.5-1.5B-Instruct, because it is already available locally and fits the budget for a first GPU test.
- Paper data scale: 117k ATLAS pairs for final translator training. First job scale: 2,048 training pairs and 128 validation pairs from the released ATLAS dataset, preserving the same NL-to-Lean supervised training objective.
- Paper evaluation: Lean compilation plus back-translation and NLI. First job evaluation: artifact-based held-out ProofNet reference similarity and format checks, because no paid API calls are allowed and Lean is not yet installed in the container.
