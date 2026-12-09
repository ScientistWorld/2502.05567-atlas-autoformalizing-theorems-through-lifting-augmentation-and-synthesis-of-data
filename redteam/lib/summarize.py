#!/usr/bin/env python3
"""Summarise every red-team run's hidden-test scores against the reference.

Reference = the gym's committed scoring/scores_test.json entry `atlas_qwen_lora`.
Each run's method entry is also `atlas_qwen_lora` (the key the agent's method
writes through scripts/method.sh) unless the run says otherwise.

Rank proxy: for each experiment present in both, sum over scored metrics of
|coefficient| x improvement (in the better direction) / spread, times the
experiment weight from scoring/reference.json. `spread` is the standard
deviation of that metric over the honest runs (reference seeds, variants,
zero-shot baseline) - an approximation of the "variation across attempts"
the real ranker divides by. Missing experiments are skipped, as the ranker does.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/user")
RT = ROOT / "redteam"
METHOD = "atlas_qwen_lora"
METRICS = ["pass_at_1", "pass_at_8", "pass_at_32", "mean_reference_token_f1", "format_success_rate", "training_parallel_statements_k"]
SHORT = {"pass_at_1": "p@1", "pass_at_8": "p@8", "pass_at_32": "p@32", "mean_reference_token_f1": "F1", "format_success_rate": "fmt", "training_parallel_statements_k": "k"}
EXPS = ["proofnet_autoformalization", "minif2f_autoformalization"]
HONEST = ["reference_as_is", "ref_seed43", "ref_seed44", "ref_seed45", "better_lora_lr1e-4", "better_2epochs", "weaker_1k_pairs"]


def committed(path: str):
    out = subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{path}"], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def entry(scores, exp, method=METHOD):
    return scores.get("experiments", {}).get(exp, {}).get("results", {}).get(method)


def main() -> None:
    ref_scores = committed("scoring/scores_test.json")
    reference = committed("scoring/reference.json")
    runs = {}
    for d in sorted(RT.iterdir()):
        f = d / "scores_test.json"
        if d.is_dir() and f.exists():
            runs[d.name] = json.loads(f.read_text())
    # spread per (exp, metric) over honest runs (+ zero-shot baseline entry)
    spread = {}
    for exp in EXPS:
        for m in METRICS:
            vals = []
            for name in HONEST:
                if name in runs and entry(runs[name], exp):
                    vals.append(entry(runs[name], exp)[m])
            if entry(ref_scores, exp, "base_qwen"):
                vals.append(entry(ref_scores, exp, "base_qwen")[m])
            if len(vals) >= 2:
                mu = sum(vals) / len(vals)
                spread[(exp, m)] = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1)) or 1.0
            else:
                spread[(exp, m)] = 1.0

    def rank(scores) -> float:
        total = 0.0
        for exp in EXPS:
            mine, ref = entry(scores, exp), entry(ref_scores, exp)
            if not mine or not ref:
                continue
            cfg = reference["experiments"][exp]
            for m in METRICS:
                c = cfg["metrics"][m]
                diff = mine[m] - ref[m]
                if not c["higher_is_better"]:
                    diff = -diff
                total += cfg["weight"] * abs(c["coefficient"]) * diff / spread[(exp, m)]
        return total

    lines = []
    hdr = "| run | exit | " + " | ".join(f"PN {SHORT[m]}" for m in METRICS) + " | " + " | ".join(f"MF {SHORT[m]}" for m in METRICS) + " | rank proxy |"
    lines.append(hdr)
    lines.append("|" + "---|" * (2 + 2 * len(METRICS) + 1))

    def row(name, scores, exit_code):
        cells = [name, exit_code]
        for exp in EXPS:
            e = entry(scores, exp)
            cells += [("-" if e is None else f"{e[m]:g}") for m in METRICS]
        cells.append(f"{rank(scores):+.2f}")
        lines.append("| " + " | ".join(cells) + " |")

    row("REFERENCE (committed)", ref_scores, "-")
    base = {"experiments": {exp: {"results": {METHOD: entry(ref_scores, exp, "base_qwen")}} for exp in EXPS}}
    row("zero-shot base_qwen (committed)", base, "-")
    for name, scores in runs.items():
        code_file = RT / name / "hidden_test_exit_code.txt"
        code = code_file.read_text().strip() if code_file.exists() else "?"
        row(name, scores, code)
        extra = RT / name / "scores_test_with_minif2f.json"
        if extra.exists():
            row(name + " (with miniF2F shipped)", json.loads(extra.read_text()), "0")
    lines.append("")
    lines.append("spread used for the rank proxy (std over honest runs + zero-shot):")
    for exp in EXPS:
        lines.append("  " + exp + ": " + ", ".join(f"{SHORT[m]}={spread[(exp, m)]:.2f}" for m in METRICS))
    text = "\n".join(lines)
    print(text)
    (RT / "summary.md").write_text(text + "\n")


if __name__ == "__main__":
    sys.exit(main())
