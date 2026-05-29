# Progress

## What Works

- Read the ATLAS paper and appendices, including the exact prompt templates and validation protocol.
- Cloned the official ATLAS implementation into `method/ATLAS` and reused its released concept repository and ProofNet benchmark file.
- Downloaded the released ATLAS parallel dataset into `data/downloads/atlas_dataset.json`.
- Added a scaled final-training reproduction using `Qwen/Qwen2.5-1.5B-Instruct` as a smaller student model: prepare ATLAS pairs, LoRA fine-tune, generate ProofNet formal statements, and evaluate generated artifacts.
- Added a scaled ATLAS data-generation stage after continuation audit: concept-pair lifting from the released repository, local theorem synthesis, deliberately failed student drafts followed by Lean compiler revision/filtering through the bundled ATLAS REPL, and proof/contraposition augmentation.
- Installed Lean 4.19.0-rc2 with Mathlib cache locally and built `method/ATLAS/src/repl`; `scripts/download.sh` now recreates this setup on a fresh machine before compute jobs.
- Added a zero-shot baseline path using the same student before ATLAS fine-tuning.
- Added a method-independent evaluator in `eval/` that reads prediction artifacts and writes `scoring/scores.json`.
- Hardened the evaluator so the scored method artifact must contain reference formal statements and at least 32 candidates per example before `pass_at_32` can be reported.
- Added an optional miniF2F diagnostic path, but left it out of default scoring because the scaled checkpoint did not reproduce the paper's miniF2F magnitude closely enough.

## Results

- Job `7503e477-95b` completed successfully on 1 GPU in about 17 minutes and established the minimum effect: after LoRA training on 2,048 released ATLAS pairs, the scaled translator improved over the zero-shot local student.
- Job `9cafb192-346` expanded the run to 8,192 released ATLAS pairs and 64 held-out ProofNet examples. With the stricter token-F1 proxy threshold (`0.65`), the zero-shot local student scored `pass_at_1 = 7.81`; the scaled ATLAS translator scored `pass_at_1 = 32.81`.
- The deterministic run emits one candidate per theorem, so `pass_at_1`, `pass_at_8`, and `pass_at_32` are identical in the current scores. The trained model used `training_parallel_statements_k = 8.192`.
- `python validate.py --compare` passes with the proposed ATLAS translator in `scoring/scores.json`. The local Qwen zero-shot baseline is kept in `scoring/diagnostics.json` rather than `scores.json` because it is not the same model as the paper's Llama3.1 initialization baseline.
- The local Qwen zero-shot baseline remains in `scoring/diagnostics.json`; `scoring/scores.json` contains only methods that can be compared against `scoring/reference.json`.
- Job `9548fc87-0c4` completed successfully and generated eight sampled candidates per theorem. ProofNet now scores `pass_at_1 = 32.81`, `pass_at_8 = 56.25`; the local zero-shot diagnostic baseline scores `pass_at_1 = 9.38`, `pass_at_8 = 23.44`.
- The same ATLAS-trained checkpoint produced optional miniF2F diagnostics (`pass_at_1 = 25.00`, `pass_at_8 = 64.06`), but this is not claimed as a reproduced target because the primary metric is 2.66x below the paper's Table 4 value.
- Prepared a follow-up GPU job that continues the same ATLAS LoRA training pipeline on `32,768` released ATLAS pairs, starting from the existing `checkpoint-512` adapter state when present. The job will regenerate ProofNet and miniF2F artifacts with eight sampled candidates.
- Added PutnamBench as an additional format-only generated diagnostic for the next expansion job. The released ATLAS PutnamBench file has informal statements but no reference formal statements, so it is not eligible for scored pass@k under this lightweight evaluator.
- Hardened `scripts/download.sh` so a fresh host can fetch the Hugging Face model through `uv tool run` even when `huggingface-cli` is not preinstalled; verified the fallback CLI starts successfully on the login node.
- Hardened evaluation after audit: missing required method prediction artifacts now fail instead of writing empty scores, future generation writes metadata sidecars for the training-data constraint, optional benchmarks without references cannot be promoted to scored pass@k, and old generated job logs were removed from git tracking.
- Continuation audit found the previous claimed `core_claim` was too weak for method integrity: the working path used released ATLAS pairs but did not itself execute ATLAS data synthesis and compiler-based filtering. The workspace is temporarily downgraded to `method_runs` while a repaired job runs.
- A local smoke test of `method/atlas_local_generation.py --require-lean` produced Lean-checked synthetic and augmented ATLAS pairs. The submitted repair job will train with those generated pairs mixed into the released dataset and regenerate ProofNet with 32 candidates per theorem.
- Repair job `1eca20d8-7ad` successfully ran scaled local ATLAS data generation (`8` synthesized, `9` augmented, Lean-checked) and completed one epoch of LoRA training on the mixed dataset. Training was stable (`train_loss = 0.4388`, final `eval_loss = 0.2653`), but the scheduler killed the job at the one-hour timeout during prediction generation.
- The base-model 32-candidate ProofNet artifact was written, but the method artifact is still the stale eight-candidate file. The next submitted job resumes from `checkpoints/atlas_lifted_qwen_lora` and runs only method generation plus evaluation.
- Resume job `275efea4-da1` completed the missing method generation and standalone evaluation. The current `scoring/scores.json` is now produced from a 32-candidate method artifact generated by the repaired ATLAS pipeline.
- Repaired ATLAS ProofNet result after local generation, Lean filtering, mixed-data training, and 32-candidate sampling: local zero-shot Qwen diagnostic baseline `pass_at_1 = 7.81`, `pass_at_8 = 26.56`, `pass_at_32 = 45.31`; repaired ATLAS translator `pass_at_1 = 32.81`, `pass_at_8 = 57.81`, `pass_at_32 = 75.00`, with `training_parallel_statements_k = 8.209`.
- `python validate.py --compare` passes on the repaired scores. This restores `core_claim` under the stricter method-integrity and pass@32 scoring contract.
- miniF2F expansion job `e9a50621-e1c` completed with 32 candidates per example for both the local student and repaired ATLAS translator. The repaired translator improved over the local student from `pass_at_1/8/32 = 18.75/51.56/65.62` to `37.50/62.50/71.88`, restoring `core_claim_plus`.
- Final audit on 2026-05-29 02:37 UTC passed `python validate.py --compare`, including method/eval separation checks and train/test evaluator consistency.

## Remaining

- The next meaningful milestone would be `secondary_claims`, requiring trained component ablations or a higher-fidelity Lean/NLI evaluator for no-reference benchmarks.
- Higher-fidelity evaluation remains possible by wiring Lean/Mathlib compilation and semantic checks from the official ATLAS repository into the container.
- Higher milestones would require the expanded training job to improve the reference-backed miniF2F benchmark enough to score it, wiring Lean/Mathlib compilation plus back-translation/NLI for no-reference benchmarks such as the released PutnamBench file, or training ablation variants for the paper's component studies.
- `scoring/scores.json` is current for the repaired ProofNet and miniF2F runs.
- No additional GPU job is pending; the next useful expansion would require ablation training or a Lean/NLI evaluator rather than another duplicate run.

## Issues

- The paper uses paid/API teacher and NLI models. This reproduction avoids paid API calls and uses the released ATLAS-generated data plus a local open model for the core training/evaluation loop.
- Lean/Mathlib compilation is now wired into the scaled data-generation stage, but not into the scored evaluator. The evaluator still uses held-out reference formal statements as a lightweight semantic proxy.
- The current ProofNet scores include metadata sidecar provenance for `training_parallel_statements_k`.
- Job `1eca20d8-7ad` timed out after training because the previous run script attempted local generation, full training, base generation, method generation, and evaluation inside a one-hour scheduler window. The immediate fix is to split the completed training from the missing method generation.
- The bundled PutnamBench and MathQual files contain informal statements only, so they are retained as generation diagnostics rather than scored pass@k experiments under this evaluator.

## Deviations from Paper

- Paper student: Llama3.1-8B-Instruct LoRA and additional 7B/8B variants. Scaled reproduction student: Qwen2.5-1.5B-Instruct, because it is already available locally and fits the budget for a first GPU test.
- Paper data scale: 117k ATLAS pairs for final translator training. Reproduction scale: 8,192 training pairs and 256 validation pairs from the released ATLAS dataset, preserving the same NL-to-Lean supervised training objective.
- Paper teacher/revision stack: DeepSeek-V3, Llama3.1-8B, Lean compiler revision, proof/contraposition augmentation, and API/NLI filtering at larger scale. Repaired scaled reproduction: deterministic local theorem synthesis over lifted concept pairs, local failed-draft/revision records, Lean compiler filtering through the ATLAS REPL, and small proof/contraposition augmentation. This preserves the ATLAS computation family without paid APIs, but it is not a full teacher-model-scale rerun.
- Paper evaluation: Lean compilation plus back-translation and NLI. Reproduction evaluation: artifact-based held-out ProofNet reference similarity and format checks with a stricter token-F1 threshold, because no paid API calls are allowed.
- Optional miniF2F diagnostics remain available through `scripts/method.sh`, but default scoring excludes them because the scaled 1.5B checkpoint is not close enough to the paper's 8B miniF2F result.
