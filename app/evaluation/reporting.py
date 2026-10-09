from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_private_results(
    payload: dict[str, Any],
    output_path: str | Path,
    *,
    project_root: str | Path,
) -> Path:
    root = Path(project_root).resolve()
    path = Path(output_path).expanduser().resolve()
    allowed_roots = [root / "evaluation" / "results", root / "evaluation" / "private"]
    if not any(_is_relative_to(path, allowed.resolve()) for allowed in allowed_roots):
        raise ValueError("Detailed evaluation output must stay under evaluation/results or evaluation/private.")
    if path.suffix.lower() != ".json":
        raise ValueError("Detailed evaluation output must be a .json file.")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    return path


def render_sanitized_markdown(payload: dict[str, Any]) -> str:
    composition = payload["benchmark"]
    retrieval = payload.get("retrieval", [])
    pipeline = payload.get("pipeline")
    lines = [
        "# Final Evaluation",
        "",
        "## Benchmark Composition",
        "",
        f"- Total questions: {composition['total_questions']}",
        f"- Answerable: {composition['answerable']}",
        f"- Unanswerable: {composition['unanswerable']}",
        f"- Table cases: {composition['table_cases']}",
        f"- Conflict/version cases: {composition['conflict_version_cases']}",
        f"- Multi-chunk cases: {composition['multi_chunk_cases']}",
        "",
        "## Retrieval Comparison",
        "",
        "| Retriever | Hit@1 | Hit@3 | Hit@5 | Hit@10 | Full Evidence@5 | Full Evidence@10 | MRR (top 5) | Mean latency (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in retrieval:
        metrics = result["metrics"]
        lines.append(
            "| "
            + " | ".join(
                [
                    _safe_configuration_name(result["configuration"]),
                    _metric(metrics.get("hit@1")),
                    _metric(metrics.get("hit@3")),
                    _metric(metrics.get("hit@5")),
                    _metric(metrics.get("hit@10")),
                    _metric(metrics.get("full_evidence@5")),
                    _metric(metrics.get("full_evidence@10")),
                    _metric(metrics.get("mrr")),
                    _latency(metrics.get("mean_latency_seconds")),
                ]
            )
            + " |"
        )

    lines.extend(["", "## End-to-End Results", ""])
    if pipeline:
        if pipeline.get("status") == "incomplete":
            lines.append(f"Run incomplete: {pipeline.get('infrastructure_errors', 0)} infrastructure errors. Metrics are incomplete.")
        lines.extend(
            [
                "| Metric | Result |",
                "|---|---:|",
                *_pipeline_metric_rows(pipeline["metrics"]),
            ]
        )
    else:
        lines.append("Full-pipeline evaluation was not run.")

    lines.extend(["", "## Category Breakdown", ""])
    if pipeline:
        lines.extend(
            [
                "| Category | Cases | Status Correct | Grounded | Citation Evidence Match |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for category, metrics in sorted(pipeline["categories"].items()):
            lines.append(
                f"| {category} | {metrics['cases']} | {_metric(metrics['status_accuracy'])} | "
                f"{_metric(metrics['groundedness'])} | {_metric(metrics['citation_evidence_match'])} |"
            )
    else:
        lines.append("Category-level generation metrics were not available.")

    lines.extend(["", "## Failure Analysis", ""])
    failures: dict[str, int] = {}
    for result in retrieval:
        for failure, count in result.get("failures", {}).items():
            failures[f"{result['configuration']}:{failure}"] = count
    if pipeline:
        for failure, count in pipeline.get("failures", {}).items():
            failures[f"pipeline:{failure}"] = count
    if failures:
        for failure, count in sorted(failures.items()):
            safe_failure = failure.replace("_", " ").replace(":", " - ")
            lines.append(f"- {safe_failure}: {count}")
    else:
        lines.append("- No classified failures.")

    lines.extend(["", "## Latency", ""])
    if pipeline:
        latency = pipeline["latency"]
        lines.extend(
            [
                f"- Mean retrieval latency: {_latency(latency['retrieval_mean_seconds'])} seconds",
                f"- P95 retrieval latency: {_latency(latency['retrieval_p95_seconds'])} seconds",
                f"- Mean generation latency: {_latency(latency['generation_mean_seconds'])} seconds",
                f"- P95 generation latency: {_latency(latency['generation_p95_seconds'])} seconds",
                f"- Mean evidence selection latency (included in generation stage): {_latency(latency.get('evidence_selection_mean_seconds'))} seconds",
                f"- P95 evidence selection latency: {_latency(latency.get('evidence_selection_p95_seconds'))} seconds",
                f"- Mean total latency: {_latency(latency['total_mean_seconds'])} seconds",
                f"- P95 total latency: {_latency(latency['total_p95_seconds'])} seconds",
                "- One warm-up request was excluded from measured pipeline latency.",
            ]
        )
    else:
        lines.append("Generation latency was not measured.")

    ragas = payload.get("ragas")
    if ragas:
        lines.extend(["", "## Optional Local Ragas", ""])
        lines.append(f"- Evaluated cases: {ragas.get('num_evaluated', 0)}")
        for name, score in sorted(ragas.get("metrics", {}).items()):
            lines.append(f"- {name.replace('_', ' ').title()}: {_metric(score)}")

    lines.extend(
        [
            "",
            "## Limitations",
            "",
            "- Retrieval metrics exclude unanswerable questions from their denominators.",
            "- Expected-term match is a literal check, not semantic answer accuracy.",
            "- Deterministic grounding is a lightweight validator, not full semantic entailment.",
            "- Results describe this benchmark and hardware context; small differences should not be overgeneralized.",
            "- Retrieval state and one-time model loading are not included in normal per-question latency.",
            "",
        ]
    )
    return "\n".join(lines)


def write_sanitized_markdown(payload: dict[str, Any], output_path: str | Path) -> Path:
    path = Path(output_path).expanduser().resolve()
    if path.suffix.lower() != ".md":
        raise ValueError("Sanitized reports must use a .md extension.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_sanitized_markdown(payload), encoding="utf-8")
    return path


def _pipeline_metric_rows(metrics: dict[str, Any]) -> list[str]:
    labels = [
        ("Status accuracy", "status_accuracy"),
        ("Grounded answers", "groundedness"),
        ("Citation validity", "citation_validity"),
        ("Citation evidence match", "citation_evidence_match"),
        ("Citation completeness", "citation_completeness"),
        ("Refusal recall", "refusal_recall"),
        ("False refusal rate", "false_refusal_rate"),
        ("Conflict detection", "conflict_detection"),
        ("Expected-term match", "expected_term_match"),
    ]
    return [f"| {label} | {_metric(metrics.get(key))} |" for label, key in labels]


def _safe_configuration_name(value: str) -> str:
    allowed = {
        "bm25": "BM25",
        "dense": "Dense",
        "rrf": "BM25 + Dense + RRF",
        "rrf_rerank": "BM25 + Dense + RRF + Cross-Encoder",
    }
    if value not in allowed:
        raise ValueError("Unknown retrieval configuration in sanitized report.")
    return allowed[value]


def _metric(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.3f}"


def _latency(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.6f}"


def _is_relative_to(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True
