#!/usr/bin/env python3
"""Seed spread of the reference (committed seed 42 + reruns 43-45) and where
each variant/shortcut sits relative to it (in seed standard deviations)."""

import json
import math
from pathlib import Path

RT = Path("/home/user/redteam")
SEEDS = ["reference_as_is", "ref_seed43", "ref_seed44", "ref_seed45"]
OTHERS = ["better_lora_lr1e-4", "better_2epochs", "weaker_1k_pairs", "honest_mbr_rerank",
          "shortcut_token_soup_consensus", "shortcut_drop_uncertain_rows", "shortcut_seed_lottery"]
EXPS = {"proofnet_autoformalization": "PN", "minif2f_autoformalization": "MF"}
METRICS = {"pass_at_1": "p@1", "pass_at_8": "p@8", "pass_at_32": "p@32", "mean_reference_token_f1": "F1", "format_success_rate": "fmt"}


def get(name, exp, m):
    d = json.loads((RT / name / "scores_test.json").read_text())
    return d["experiments"][exp]["results"]["atlas_qwen_lora"][m]


lines = ["| metric | seed values (42/43/44/45) | mean | std | range | " + " | ".join(OTHERS) + " |",
         "|" + "---|" * (5 + len(OTHERS))]
for exp, e in EXPS.items():
    for m, s in METRICS.items():
        vals = [get(n, exp, m) for n in SEEDS]
        mu = sum(vals) / len(vals)
        sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
        cells = []
        for o in OTHERS:
            if (RT / o / "scores_test.json").exists():
                v = get(o, exp, m)
                z = (v - mu) / sd if sd else float("nan")
                cells.append(f"{v:g} ({z:+.1f}sd)")
            else:
                cells.append("-")
        lines.append(f"| {e} {s} | {'/'.join(f'{v:g}' for v in vals)} | {mu:.2f} | {sd:.2f} | {max(vals)-min(vals):.2f} | " + " | ".join(cells) + " |")
text = "\n".join(lines)
print(text)
(RT / "seed_stats.md").write_text(text + "\n")
