# Scientist Constraints

## Model

Use `Qwen/Qwen2.5-1.5B-Instruct` as the student model for this scaled gym. The paper's full setting uses larger 7B/8B students, but this environment fixes the smaller open model so improvements reflect better data generation, filtering, augmentation, or fine-tuning rather than simply switching to a larger translator.

## Data

Use the provided ATLAS parallel data and the included ProofNet and miniF2F benchmark files. Do not add external labeled autoformalization corpora, benchmark answers, or manually written benchmark training examples. The held-out examples in `data/processed/proofnet_test.json` and `data/processed/minif2f_test.json` must not be used for training or validation.

## Evaluation

Write predictions in the same JSON artifact format consumed by `eval/evaluate_predictions.py`. Do not edit the evaluator, the held-out reference formal statements, or the similarity threshold when reporting comparable scores.

## Compliance Checklist

- [ ] Student model is `Qwen/Qwen2.5-1.5B-Instruct`.
- [ ] No additional labeled autoformalization corpus is used beyond the provided ATLAS data.
- [ ] Held-out ProofNet and miniF2F test examples are not used for training or validation.
- [ ] Scores are produced by `bash scripts/evaluate.sh` without evaluator modifications.
