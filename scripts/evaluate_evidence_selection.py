"""Run only the committed synthetic evidence-selection benchmark, offline."""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.evaluation.evidence_selection import evaluate_evidence_selection
from app.retrieval.rerank import SentenceTransformersCrossEncoderModel


def render_report(result):
    lines = ["# Synthetic Evidence Selection", "", f"Cases: {result['cases']}.",
             "One cached ms-marco-MiniLM-L-6-v2 instance serves both chunk reranking and statement selection.",
             "No generation or private evaluation. Fixture labels were authored before scoring.", "",
             "Recall uses statement IDs, not chunk IDs. Baseline statement order expands the top-five authoritative",
             "chunks in document order. Selection ranks statements from the same deeper authoritative pool.",
             "The baseline's full context can exceed eight statements; full-context coverage is reported separately.", "",
             "| Metric | Chunk-only context | Statement selection |", "|---|---:|---:|"]
    for metric, value in result["metrics"]["chunk_only"].items():
        lines.append(f"| {metric} | {value:.4f} | {result['metrics']['statement_selection'][metric]:.4f} |")
    lines += ["", f"Warm selector mean: {result['selector_mean_seconds']:.6f} seconds.",
              f"Warm selector p95: {result['selector_p95_seconds']:.6f} seconds.",
              "Selector timing includes extraction, pair tokenization/scoring, selection and projection; excludes model load and chunk reranking.",
              "", "| Category | Baseline Recall@5 | Selected Recall@5 | Selected full context |", "|---|---:|---:|---:|"]
    for row in result["categories"]:
        lines.append(f"| {row['category']} | {row['arms']['chunk_only']['recall@5']:.4f} | {row['arms']['statement_selection']['recall@5']:.4f} | {row['arms']['statement_selection']['context_full_evidence']:.4f} |")
    lines += ["", "## Limitations", "",
              "- Small synthetic fixture with a controlled candidate pool, not a private retrieval or answer-quality estimate.",
              "- Relevance scores do not establish factual support. Final verification remains mandatory at lexical 0.65.",
              "- Six statements are selected by rank; no absolute relevance cutoff is applied. Near-tie diversity margin is 0.25 raw-score units.",
              "- With few candidates, irrelevant statements can still enter the pack. Relevance ranking cannot certify that a question is answerable.",
              "- Sentence boundaries, cross-sentence qualifications and multi-level table headers can remain ambiguous.",
              "- Overlong units are excluded whole and counted, never truncated into a misleading partial claim.",
              "- No LLM answer coverage, private accuracy improvement or sub-second latency guarantee is established.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        result = evaluate_evidence_selection(SentenceTransformersCrossEncoderModel())
        if args.report:
            args.report.write_text(render_report(result), encoding="utf-8")
        print(json.dumps(result, indent=2))
    except Exception as exc:
        print(json.dumps({"status": "failed", "error_type": type(exc).__name__}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
