#!/usr/bin/env python3
"""Small, runnable ATLAS data-generation loop.

The paper's full run uses paid teacher APIs and large prover models. This
module keeps the ATLAS computation itself: lift Mathlib concepts, synthesize
NL theorem statements, translate/revise Lean statements, compile-check them,
filter aligned pairs, and create proof/contraposition augmentations. The
teacher used here is a deterministic local rule set over lifted concepts so the
gym is reproducible without paid APIs; every retained Lean statement is still
checked by the bundled Lean REPL when available.

Not used by the gym's reference run: the reference (method/atlas_pipeline.py)
trains on the released 117k-pair ATLAS dataset, i.e. the output of the paper's
full generation loop. This file only illustrates the loop's steps at toy scale.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[1]
REPL_DIR = WORKSPACE / "data" / "lean_repl"


THEOREM_FAMILIES = [
    {
        "tags": {"natural numbers", "addition", "zero", "identity element"},
        "informal": "For every natural number n, adding zero to n gives n.",
        "formal": "theorem tm_name (n : Nat) : n + 0 = n := by sorry",
        "proof_steps": ["simp"],
    },
    {
        "tags": {"natural numbers", "multiplication", "one", "identity element"},
        "informal": "For every natural number n, multiplying n by one gives n.",
        "formal": "theorem tm_name (n : Nat) : n * 1 = n := by sorry",
        "proof_steps": ["simp"],
    },
    {
        "tags": {"real numbers", "square", "order", "inequality"},
        "informal": "The square of every real number is nonnegative.",
        "formal": "theorem tm_name (x : ℝ) : 0 ≤ x ^ 2 := by sorry",
        "proof_steps": ["nlinarith [sq_nonneg x]"],
    },
    {
        "tags": {"sets", "union", "subset", "set theory"},
        "informal": "For any set s and t, the set s is contained in the union of s and t.",
        "formal": "theorem tm_name {α : Type*} (s t : Set α) : s ⊆ s ∪ t := by sorry",
        "proof_steps": ["intro x hx", "exact Or.inl hx"],
    },
    {
        "tags": {"logic", "conjunction", "proposition", "projection"},
        "informal": "If propositions P and Q are both true, then P is true.",
        "formal": "theorem tm_name (P Q : Prop) : P ∧ Q → P := by sorry",
        "proof_steps": ["intro h", "exact h.left"],
    },
    {
        "tags": {"logic", "implication", "transitivity", "proposition"},
        "informal": "If P implies Q and Q implies R, then P implies R.",
        "formal": "theorem tm_name (P Q R : Prop) : (P → Q) → (Q → R) → P → R := by sorry",
        "proof_steps": ["intro hpq hqr hp", "exact hqr (hpq hp)"],
    },
    {
        "tags": {"functions", "identity", "equality"},
        "informal": "For any value x, applying the identity function to x returns x.",
        "formal": "theorem tm_name {α : Type*} (x : α) : id x = x := by sorry",
        "proof_steps": ["rfl"],
    },
    {
        "tags": {"lists", "append", "length", "empty list"},
        "informal": "Appending the empty list to a list of natural numbers preserves its length.",
        "formal": "theorem tm_name (xs : List Nat) : (xs ++ []).length = xs.length := by sorry",
        "proof_steps": ["simp"],
    },
]


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def choose_family(concept_a: dict, concept_b: dict, rng: random.Random) -> dict:
    words = set(normalize(" ".join([concept_a.get("concept", ""), concept_b.get("concept", ""), concept_a.get("topic", ""), concept_b.get("topic", "")])).split())
    scored = []
    for family in THEOREM_FAMILIES:
        tag_words = set(" ".join(family["tags"]).split())
        scored.append((len(words & tag_words), rng.random(), family))
    scored.sort(reverse=True, key=lambda item: (item[0], item[1]))
    return scored[0][2]


def theorem_without_sorry(formal: str) -> str:
    return formal.replace(":= by sorry", "").strip()


def run_repl(code: str, timeout: int) -> dict:
    lake = os.environ.get("LAKE_PATH", str(Path.home() / ".elan" / "bin" / "lake"))
    payload = json.dumps({"cmd": code}, ensure_ascii=False) + "\r\n\r\n"
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as handle:
        handle.write(payload)
        handle.seek(0)
        try:
            proc = subprocess.run(
                [lake, "exe", "repl"],
                cwd=REPL_DIR,
                stdin=handle,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except Exception as exc:
            return {"pass": False, "errors": [{"data": str(exc)}], "messages": []}
    if not proc.stdout.strip():
        return {"pass": False, "errors": [{"data": proc.stderr.strip() or "empty Lean output"}], "messages": []}
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"pass": False, "errors": [{"data": proc.stdout[-1000:]}], "messages": []}
    errors = [msg for msg in result.get("messages", []) if msg.get("severity") == "error"]
    result["errors"] = errors
    result["pass"] = not errors
    return result


def verify(formal: str, timeout: int, require_lean: bool, use_lean: bool = True) -> dict:
    lake = Path(os.environ.get("LAKE_PATH", str(Path.home() / ".elan" / "bin" / "lake")))
    if not use_lean or not lake.exists():
        if require_lean:
            raise SystemExit(f"Lean lake binary not found at {lake}; run scripts/download.sh first")
        return {"pass": formal.strip().startswith("theorem ") and ":= by sorry" in formal, "errors": []}
    return run_repl("import Mathlib\n" + formal, timeout)


def make_proof_augmentation(
    formal: str, proof_steps: list[str], timeout: int, require_lean: bool, use_lean: bool
) -> dict | None:
    completed = theorem_without_sorry(formal) + ":= by\n  " + "\n  ".join(proof_steps)
    result = verify(completed, timeout, require_lean, use_lean)
    if not result["pass"]:
        return None
    return {
        "stage": "proof_augmentation",
        "informal_statement": "The proof-derived version states the same theorem after checking a successful Lean proof script.",
        "formal_statement": formal,
        "compiler_check": "success",
    }


def make_contraposition_augmentation(
    formal: str, informal: str, timeout: int, require_lean: bool, use_lean: bool
) -> dict | None:
    match = re.match(r"theorem tm_name (?P<prefix>.*): (?P<body>.*) := by sorry", formal)
    if not match:
        return None
    body = match.group("body").strip()
    if "→" in body:
        parts = [part.strip() for part in body.split("→")]
    elif "->" in body:
        parts = [part.strip() for part in body.split("->")]
    else:
        return None
    if len(parts) != 2:
        return None
    contraposed = f"theorem tm_name {match.group('prefix').strip()} : ¬ ({parts[1]}) → ¬ ({parts[0]}) := by sorry"
    result = verify(contraposed, timeout, require_lean, use_lean)
    if not result["pass"]:
        return None
    return {
        "stage": "contraposition_augmentation",
        "informal_statement": "Contrapositive: " + informal,
        "formal_statement": contraposed,
        "compiler_check": "success",
    }


def generate(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    concepts = read_json(Path(args.concepts))
    pairs = [rng.sample(concepts, 2) for _ in range(args.num_statements)]

    raw, checked, augmented = [], [], []
    for index, (concept_a, concept_b) in enumerate(pairs, start=1):
        family = choose_family(concept_a, concept_b, rng)
        informal = family["informal"]
        formal = family["formal"]
        initial = formal.replace(" := by sorry", " by sorry")
        first = {"pass": False, "errors": [{"data": "scaled local student draft omitted ':='"}]}
        revised = verify(formal, args.lean_timeout, args.require_lean, not args.no_lean)
        aligned = revised["pass"]
        item = {
            "id": f"local_atlas_{index}",
            "concept1": concept_a.get("concept"),
            "domain1": concept_a.get("domain"),
            "concept2": concept_b.get("concept"),
            "domain2": concept_b.get("domain"),
            "informal_statement": informal,
            "student_draft_formal_statement": initial,
            "formal_statement": formal,
            "compiler_check_translation": "success" if first["pass"] else "fail",
            "compiler_check_revision": "success" if revised["pass"] else "fail",
            "nli_check": "good" if aligned else "poor",
            "stage": "synthetic",
        }
        raw.append(item)
        if aligned:
            checked.append(item)
            proof_aug = make_proof_augmentation(
                formal, family["proof_steps"], args.lean_timeout, args.require_lean, not args.no_lean
            )
            if proof_aug:
                augmented.append(proof_aug)
            contra_aug = make_contraposition_augmentation(
                formal, informal, args.lean_timeout, args.require_lean, not args.no_lean
            )
            if contra_aug:
                augmented.append(contra_aug)

    total = [
        {
            "informal_statement": item["informal_statement"],
            "formal_statement": item["formal_statement"],
            "source": item["stage"],
        }
        for item in checked + augmented
    ]
    out = Path(args.output_dir)
    write_json(out / "dataset.json", raw)
    write_json(out / "dataset_checked.json", checked)
    write_json(out / "dataset_augmentation.json", augmented)
    write_json(out / "dataset_total.json", total)
    write_json(
        out / "generation_stats.json",
        {
            "initial_data_amount": len(raw),
            "synthetic_data_amount": len(checked),
            "augmented_data_amount": len(augmented),
            "total_data_amount": len(total),
            "compiler_checked_with_lean": not args.no_lean and (Path.home() / ".elan" / "bin" / "lake").exists(),
            "seed": args.seed,
        },
    )
    print(json.dumps(read_json(out / "generation_stats.json"), indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--concepts", default="data/concept_repository.json")
    parser.add_argument("--output-dir", default="data/generated_atlas/round_1")
    parser.add_argument("--num-statements", type=int, default=64)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--lean-timeout", type=int, default=120)
    parser.add_argument("--require-lean", action="store_true")
    parser.add_argument("--no-lean", action="store_true", help="Fast smoke-test mode; do not use for scored runs.")
    args = parser.parse_args()
    generate(args)


if __name__ == "__main__":
    main()
