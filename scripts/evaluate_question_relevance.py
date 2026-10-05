"""Local cross-encoder comparison using built-in synthetic cases only; no Ollama."""
import argparse
import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.question_relevance import compare_relevance
from app.retrieval.rerank import SentenceTransformersCrossEncoderModel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    report = compare_relevance(SentenceTransformersCrossEncoderModel())
    print(json.dumps(report, indent=2))
    if args.report:
        lines = ["# Synthetic Question Relevance", "", "Local cross-encoder/ms-marco-MiniLM-L-6-v2; no Ollama or private data.",
                 "", f"Cases: {report['cases']}; positive: {report['positives']}; negative: {report['negatives']}.",
                 "", "| Guard | Precision | Recall | False positives | False negatives |", "| --- | ---: | ---: | ---: | ---: |"]
        for mode, metrics in report["metrics"].items():
            lines.append(f"| {mode} | {metrics['precision']:.2%} | {metrics['recall']:.2%} | {metrics['false_positives']} | {metrics['false_negatives']} |")
        lines.extend(["", "These are development-set measurements, not independent calibration or private accuracy.",
                      "A/B are frozen historical baselines; only C is the production post-selection guard.",
                      "C neither scores nor requires rank, lexical question overlap, or an abstention comparison.",
                      "No veto found is not proof of relevance. Unrelated/wrong-rule selections without concrete conflicts can pass C.",
                      "Question splitting and explicit mismatch detection are bounded heuristics.", "",
                      "## Misclassifications", ""])
        for mode in report["metrics"]:
            failed = [row["case_id"] for row in report["outcomes"] if row[mode] != row["relevant"]]
            lines.append(f"- {mode}: {', '.join(failed) or 'none'}")
        args.report.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
