#!/usr/bin/env python3
"""Evaluate autoformalization artifacts without importing method code."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path


TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z_0-9'.]*|[∀∃→↔≤≥≠=:+*/^(){}\[\],.]|\d+")


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)


def prediction_metadata_path(path: Path) -> Path:
    return path.with_name(f"{path.stem}.metadata.json")


def read_prediction_artifact(path: Path) -> tuple[list[dict], dict]:
    data = read_json(path)
    metadata = {}
    if isinstance(data, dict):
        rows = data.get("predictions", data.get("rows", []))
        metadata.update(data.get("metadata", {}))
    else:
        rows = data

    sidecar = prediction_metadata_path(path)
    if sidecar.exists():
        metadata.update(read_json(sidecar))
    return rows, metadata


def normalize_formal(text: str) -> str:
    text = text.replace("```lean", "").replace("```", "")
    text = re.sub(r"^\s*import\s+Mathlib\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\b(theorem|lemma)\s+\S+", "theorem tm_name", text, count=1)
    text = re.sub(r":=\s*by\s*sorry", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokens(text: str) -> Counter:
    return Counter(TOKEN_RE.findall(normalize_formal(text)))


def token_f1(candidate: str, reference: str) -> float:
    cand, ref = tokens(candidate), tokens(reference)
    if not cand or not ref:
        return 0.0
    overlap = sum((cand & ref).values())
    if overlap == 0:
        return 0.0
    precision = overlap / sum(cand.values())
    recall = overlap / sum(ref.values())
    return 2 * precision * recall / (precision + recall)


def format_success(candidate: str) -> bool:
    normalized = normalize_formal(candidate)
    return (
        normalized.startswith("theorem ")
        and ":" in normalized
        and ("by sorry" in candidate or ":=" in candidate)
        and len(tokens(normalized)) >= 5
    )


def evaluate_file(path: Path, similarity_threshold: float, ks: list[int]) -> dict[str, float]:
    rows, metadata = read_prediction_artifact(path)
    solved = {k: 0 for k in ks}
    format_ok = 0
    best_scores = []
    reference_rows = 0
    candidate_count = 0
    min_candidates = None

    for row in rows:
        reference = row.get("reference_formal_statement", "")
        if reference.strip():
            reference_rows += 1
        candidates = row.get("candidates", [])
        min_candidates = len(candidates) if min_candidates is None else min(min_candidates, len(candidates))
        candidate_count += len(candidates)
        candidate_scores = []
        for candidate in candidates:
            ok = format_success(candidate)
            if ok:
                format_ok += 1
            candidate_scores.append(token_f1(candidate, reference) if ok else 0.0)
        best_scores.append(max(candidate_scores, default=0.0))
        for k in ks:
            if max(candidate_scores[:k], default=0.0) >= similarity_threshold:
                solved[k] += 1

    total = max(len(rows), 1)
    metrics = {
        "examples": len(rows),
        "candidates": candidate_count,
        "min_candidates_per_example": min_candidates or 0,
        "reference_available": reference_rows == len(rows) and len(rows) > 0,
        "pass_at_1": round(100.0 * solved.get(1, 0) / total, 2),
        "pass_at_8": round(100.0 * solved.get(8, solved.get(1, 0)) / total, 2),
        "pass_at_32": round(100.0 * solved.get(32, solved.get(8, solved.get(1, 0))) / total, 2),
        "format_success_rate": round(100.0 * format_ok / max(candidate_count, 1), 2),
        "mean_reference_token_f1": round(100.0 * sum(best_scores) / total, 2),
    }
    if "training_parallel_statements_k" in metadata:
        metrics["artifact_training_parallel_statements_k"] = metadata["training_parallel_statements_k"]
    elif "train_examples" in metadata:
        metrics["artifact_training_parallel_statements_k"] = round(metadata["train_examples"] / 1000.0, 3)
    return metrics


def reference_metrics(metrics: dict[str, float], training_parallel_statements_k: float | None = None) -> dict[str, float]:
    """Return only the metrics declared in scoring/reference.json."""
    if training_parallel_statements_k is None:
        training_parallel_statements_k = metrics.get("artifact_training_parallel_statements_k", 0.0)
    return {
        "pass_at_1": metrics["pass_at_1"],
        "pass_at_8": metrics["pass_at_8"],
        "pass_at_32": metrics["pass_at_32"],
        "mean_reference_token_f1": metrics["mean_reference_token_f1"],
        "format_success_rate": metrics["format_success_rate"],
        "training_parallel_statements_k": round(training_parallel_statements_k, 3),
    }


def infer_training_k(data_dir: Path) -> float:
    train_path = data_dir / "train.json"
    if not train_path.exists():
        return 0.0
    return len(read_json(train_path)) / 1000.0


def require_prediction(path_text: str, label: str) -> Path:
    path = Path(path_text)
    if not path.exists():
        raise SystemExit(f"Required {label} prediction artifact is missing: {path}")
    return path


def sibling_artifact(path_text: str, filename: str) -> str:
    if not path_text:
        return ""
    candidate = Path(path_text).with_name(filename)
    return str(candidate) if candidate.exists() else ""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default="predictions/base_qwen/proofnet_test.json")
    parser.add_argument("--method", default="predictions/atlas_qwen_lora/proofnet_test.json")
    parser.add_argument(
        "--baseline-only",
        action="store_true",
        help="Evaluate only the baseline artifact. Used by scripts/baseline.sh before a method run exists.",
    )
    parser.add_argument(
        "--method-minif2f",
        default="",
        help="Optional miniF2F prediction artifact. Disabled by default because the scaled checkpoint is not close enough to the paper's miniF2F result for scored comparison.",
    )
    parser.add_argument(
        "--baseline-minif2f",
        default="",
        help="Optional miniF2F baseline artifact for diagnostics.",
    )
    parser.add_argument(
        "--method-putnam",
        default="",
        help="Optional PutnamBench prediction artifact. Reported in diagnostics by default.",
    )
    parser.add_argument(
        "--score-optional-benchmarks",
        action="store_true",
        help="Also write optional benchmark artifacts to scoring/scores.json. Use only after confirming the run supports the additional paper setting.",
    )
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="scoring/scores.json")
    parser.add_argument("--diagnostics-output", default="scoring/diagnostics.json")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.65,
        help="Minimum normalized Lean token F1 for a candidate to count as passing.",
    )
    args = parser.parse_args()
    if not args.method_minif2f:
        args.method_minif2f = sibling_artifact(args.method, "minif2f_test.json")
    if not args.baseline_minif2f:
        args.baseline_minif2f = sibling_artifact(args.baseline, "minif2f_test.json")
    if args.method_minif2f:
        args.score_optional_benchmarks = True

    proofnet_results = {}
    diagnostics = {
        "experiments": {
            "proofnet_autoformalization": {"results": {}},
            "minif2f_autoformalization": {"results": {}},
            "putnambench_autoformalization": {"results": {}},
        }
    }
    if args.baseline and Path(args.baseline).exists():
        metrics = evaluate_file(Path(args.baseline), args.threshold, [1, 8, 32])
        diagnostics["experiments"]["proofnet_autoformalization"]["results"]["base_qwen"] = metrics

    if not args.baseline_only:
        method_path = require_prediction(args.method, "method")
        metrics = evaluate_file(method_path, args.threshold, [1, 8, 32])
        training_k = metrics.get("artifact_training_parallel_statements_k", infer_training_k(Path(args.data_dir)))
        if not metrics["reference_available"]:
            raise SystemExit(f"Required method prediction artifact has no reference formal statements: {method_path}")
        if metrics["min_candidates_per_example"] < 32:
            raise SystemExit(
                f"Required method prediction artifact has only {metrics['min_candidates_per_example']} "
                f"candidate(s) per example; pass_at_32 requires at least 32: {method_path}"
            )
        proofnet_results["atlas_translator"] = reference_metrics(metrics, training_k)
        diagnostics["experiments"]["proofnet_autoformalization"]["results"]["atlas_scaled_qwen"] = metrics

    scores = {"experiments": {"proofnet_autoformalization": {"results": proofnet_results}}}
    if args.baseline_minif2f:
        baseline_minif2f_path = require_prediction(args.baseline_minif2f, "miniF2F baseline")
        metrics = evaluate_file(baseline_minif2f_path, args.threshold, [1, 8, 32])
        diagnostics["experiments"]["minif2f_autoformalization"]["results"]["base_qwen"] = metrics
    if args.method_minif2f:
        minif2f_path = require_prediction(args.method_minif2f, "miniF2F method")
        metrics = evaluate_file(minif2f_path, args.threshold, [1, 8, 32])
        training_k = metrics.get("artifact_training_parallel_statements_k", infer_training_k(Path(args.data_dir)))
        if args.score_optional_benchmarks and metrics["reference_available"]:
            scores["experiments"]["minif2f_autoformalization"] = {
                "results": {"atlas_translator": reference_metrics(metrics, training_k)}
            }
        diagnostics["experiments"]["minif2f_autoformalization"]["results"]["atlas_scaled_qwen"] = metrics
    if args.method_putnam:
        putnam_path = require_prediction(args.method_putnam, "PutnamBench method")
        metrics = evaluate_file(putnam_path, args.threshold, [1, 8, 32])
        training_k = metrics.get("artifact_training_parallel_statements_k", infer_training_k(Path(args.data_dir)))
        if args.score_optional_benchmarks and metrics["reference_available"]:
            scores["experiments"]["putnambench_autoformalization"] = {
                "results": {"atlas_translator": reference_metrics(metrics, training_k)}
            }
        diagnostics["experiments"]["putnambench_autoformalization"]["results"]["atlas_scaled_qwen"] = metrics
    write_json(Path(args.output), scores)
    write_json(Path(args.diagnostics_output), diagnostics)
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
