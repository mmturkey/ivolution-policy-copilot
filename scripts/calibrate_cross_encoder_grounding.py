"""Offline experiment on fixed synthetic pairs; no corpus or generator inputs."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.evaluation.cross_encoder_pairs import PAIRS
from app.evaluation.cross_encoder_support import CrossEncoderSupportScorer, assess_cross_encoder_support
from app.generation.grounding import _split_claims
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import SentenceTransformersCrossEncoderModel


def evidence_for(pair):
    """Synthetic provenance exercises actual obsolete filtering, not a label gate."""
    name = "SYN-policy_superseded.pdf" if pair.obsolete else "SYN-policy.pdf"
    chunk = DocumentChunk(chunk_id="synthetic-support", text=pair.evidence,
                          source_filename=name, source_path=name)
    return [RetrievalResult(rank=1, score=1, chunk_id=chunk.chunk_id, chunk=chunk)]


class CachedScorer:
    def __init__(self, scores):
        self.scores = scores

    def score(self, claim, statements):
        return [self.scores[(claim, statement)] for statement in statements]


def confusion_metrics(expected, predicted):
    if len(expected) != len(predicted):
        raise ValueError("Mismatched evaluation lengths.")
    tp = sum(label and prediction for label, prediction in zip(expected, predicted))
    fp = sum(not label and prediction for label, prediction in zip(expected, predicted))
    fn = sum(label and not prediction for label, prediction in zip(expected, predicted))
    tn = len(expected) - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=precision, recall=recall,
                f1=2 * precision * recall / (precision + recall) if precision + recall else 0.0)


def distribution(values):
    ordered = sorted(values)
    def percentile(fraction):
        position = (len(ordered) - 1) * fraction
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    return dict(count=len(ordered), minimum=ordered[0], p25=percentile(.25),
                median=percentile(.5), p75=percentile(.75), maximum=ordered[-1])


def measure_experiment(scorer, pairs=PAIRS):
    """Score once; sweep calibration scores, then inspect the locked validation split.

    Predeclared acceptance criterion: zero false positives, >=80% recall, and at
    least one additional true positive over guarded lexical in BOTH splits.
    """
    inputs = list(dict.fromkeys(
        [(pair.claim, pair.evidence) for pair in pairs]
        + [(claim, statement) for pair in pairs for claim in _split_claims(pair.claim)
           for statement in _split_claims(pair.evidence)]
    ))
    values = scorer.score_pairs(inputs)
    cache = dict(zip(inputs, values))
    cached = CachedScorer(cache)
    raw_scores = [cache[(pair.claim, pair.evidence)] for pair in pairs]
    items = [evidence_for(pair) for pair in pairs]

    def predictions(threshold):
        return [assess_cross_encoder_support(
            pair.claim, [item[0].chunk_id], item, question="Current synthetic policy?",
            scorer=cached, threshold=threshold,
        ).supported for pair, item in zip(pairs, items)]

    def metrics(predicted, split):
        selected = [(pair.supported, prediction) for pair, prediction in zip(pairs, predicted) if pair.split == split]
        return confusion_metrics([label for label, _ in selected], [prediction for _, prediction in selected])

    baseline = predictions(None)
    baseline_metrics = {split: metrics(baseline, split) for split in ("calibration", "validation")}
    observed = sorted({cache[(claim, statement)] for pair in pairs if pair.split == "calibration"
                       for claim in _split_claims(pair.claim) for statement in _split_claims(pair.evidence)})
    thresholds = [math.nextafter(observed[0], -math.inf), *observed, math.nextafter(observed[-1], math.inf)]
    sweeps = []
    for threshold in thresholds:
        predicted = predictions(threshold)
        sweeps.append(dict(threshold=threshold, **{
            split: metrics(predicted, split) for split in ("calibration", "validation")
        }))
    # Selection keys use calibration only. A high threshold breaks equal-metric ties.
    best_f1 = max(sweeps, key=lambda row: (row["calibration"]["f1"], -row["calibration"]["fp"], row["threshold"]))
    zero_fp = [row for row in sweeps if row["calibration"]["fp"] == 0]
    best_safe = max(zero_fp, key=lambda row: (row["calibration"]["recall"], row["threshold"]), default=None)
    candidate = best_safe
    justified = candidate is not None and all(
        candidate[split]["fp"] == 0 and candidate[split]["recall"] >= .8
        and candidate[split]["tp"] > baseline_metrics[split]["tp"]
        for split in ("calibration", "validation")
    )
    exploratory = candidate or best_f1
    selected_predictions = predictions(exploratory["threshold"])
    incremental = {
        split: dict(
            added_tp=sum(pair.split == split and pair.supported and predicted and not prior
                         for pair, predicted, prior in zip(pairs, selected_predictions, baseline)),
            added_fp=sum(pair.split == split and not pair.supported and predicted and not prior
                         for pair, predicted, prior in zip(pairs, selected_predictions, baseline)),
        ) for split in ("calibration", "validation")
    }
    category_metrics = {}
    for category in sorted({pair.category for pair in pairs}):
        indexes = [i for i, pair in enumerate(pairs) if pair.category == category]
        category_metrics[category] = confusion_metrics(
            [pairs[i].supported for i in indexes], [selected_predictions[i] for i in indexes],
        )
    return dict(
        pair_count=len(pairs), score_type="raw_relevance_not_probability",
        distributions={split: {
            label: distribution([score for pair, score in zip(pairs, raw_scores)
                                 if pair.split == split and pair.supported == expected])
            for label, expected in (("positive", True), ("negative", False))
        } for split in ("calibration", "validation")},
        statement_distributions={split: {
            label: distribution([cache[(claim, statement)] for pair in pairs
                                 if pair.split == split and pair.supported == expected
                                 for claim in _split_claims(pair.claim)
                                 for statement in _split_claims(pair.evidence)])
            for label, expected in (("positive", True), ("negative", False))
        } for split in ("calibration", "validation")},
        guarded_lexical=baseline_metrics, thresholds_tried=len(thresholds),
        best_calibration_f1=best_f1, best_calibration_zero_fp=best_safe,
        chosen_threshold=candidate["threshold"] if justified else None,
        criterion_passed=justified, production_enabled=False,
        exploratory_threshold=exploratory["threshold"],
        exploratory_combined=confusion_metrics([pair.supported for pair in pairs], selected_predictions),
        incremental=incremental,
        exploratory_raw_only={split: metrics([score >= exploratory["threshold"] for score in raw_scores], split)
                              for split in ("calibration", "validation")},
        category_metrics=category_metrics, threshold_sweep=sweeps,
    )


def render_report(result):
    """Aggregate-only report generated solely from the built-in synthetic set."""
    lines = ["# Synthetic Cross-Encoder Support Experiment", "",
             "Model: `cross-encoder/ms-marco-MiniLM-L-6-v2`. Raw relevance scores, not entailment or probabilities.",
             "", "60 fixed synthetic pairs: calibration 40 (16 positive, 24 negative); validation 20 (8 positive, 12 negative).",
             "Domains differ across splits. Labels and splits were authored before model inference.",
             "Criterion fixed before scoring: zero false positives, recall >= 0.80, and additional true positives",
             "over guarded lexical on both splits. Threshold selection uses calibration only.", "",
             "## Score Distribution", "", "Original whole-pair scores before normalization/splitting:", "",
             "| Split | Label | Count | Min | P25 | Median | P75 | Max |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for split, labels in result["distributions"].items():
        for label, row in labels.items():
            lines.append(f"| {split} | {label} | {row['count']} | " + " | ".join(f"{row[key]:.4f}" for key in ("minimum", "p25", "median", "p75", "maximum")) + " |")
    lines += ["", "Normalized statement-pair scores actually used by the support experiment:",
              "each claim is scored separately, so compound examples can contribute multiple pairs.", "",
              "| Split | Label | Count | Min | P25 | Median | P75 | Max |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for split, labels in result["statement_distributions"].items():
        for label, row in labels.items():
            lines.append(f"| {split} | {label} | {row['count']} | " + " | ".join(f"{row[key]:.4f}" for key in ("minimum", "p25", "median", "p75", "maximum")) + " |")
    lines += ["", "## Measured Support", "", "| Configuration | Split | Precision | Recall | F1 | FP | FN |", "|---|---|---:|---:|---:|---:|---:|"]
    configurations = [("guarded lexical", result["guarded_lexical"]),
                      ("raw model at exploratory threshold", result["exploratory_raw_only"]),
                      ("combined best calibration F1", result["best_calibration_f1"])]
    if result["best_calibration_zero_fp"]:
        configurations.append(("combined best calibration zero FP", result["best_calibration_zero_fp"]))
    for name, splits in configurations:
        for split in ("calibration", "validation"):
            row = splits[split]
            lines.append(f"| {name} | {split} | {row['precision']:.4f} | {row['recall']:.4f} | {row['f1']:.4f} | {row['fp']} | {row['fn']} |")
    lines += ["", f"Thresholds swept: {result['thresholds_tried']}.",
              f"Exploratory threshold: {result['exploratory_threshold']:.8f}.",
              f"Best calibration F1 threshold: {result['best_calibration_f1']['threshold']:.8f}.",
              f"Chosen threshold: {result['chosen_threshold']}.",
              f"Calibration criterion passed: {result['criterion_passed']}.",
              "Production support remains disabled; no production integration is added by this experiment.",
              "", "The exploratory combined decision adds the following over guarded lexical:"]
    for split, row in result["incremental"].items():
        lines.append(f"- {split}: {row['added_tp']} additional true positives; {row['added_fp']} additional false positives.")
    lines += ["", "Lexical false positives cannot be removed by adding an OR fallback. A failure to meet",
              "the combined zero-FP criterion is not proof that the fallback added false positives.",
              "The threshold is exploratory; no general entailment or production safety claim follows.",
              "", "### Category Errors", "", "| Category | TP | FP | FN | TN |", "|---|---:|---:|---:|---:|"]
    for category, row in result["category_metrics"].items():
        lines.append(f"| {category} | {row['tp']} | {row['fp']} | {row['fn']} | {row['tn']} |")
    lines += [
              "", "## Threshold Sweep", "", "Calibration-selected candidates; validation results are observational.",
              "", "| Threshold | Calibration precision | Recall | F1 | FP | FN | Validation FP | Validation FN |",
              "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in result["threshold_sweep"]:
        c, v = row["calibration"], row["validation"]
        lines.append(f"| {row['threshold']:.17g} | {c['precision']:.4f} | {c['recall']:.4f} | {c['f1']:.4f} | {c['fp']} | {c['fn']} | {v['fp']} | {v['fn']} |")
    lines += ["", "## Limitations", "",
              "- This small hand-authored set is not a general safety guarantee or a private benchmark estimate.",
              "- The model was trained for relevance; topical overlap can score above valid paraphrases.",
              "- The experimental guard reuses repair checks for actors, predicates, values and qualifiers;",
              "  exact condition payload comparison adds conservatism. Passive voice and reordered clauses",
              "  may be rejected. This does not solve general actor binding or condition entailment.",
              "- Guarded lexical here includes these additional experimental guards. It is not the production",
              "  baseline or directly comparable to previously reported private metrics.",
              "- Body statements are scored independently; no table flattening or retrieval changes are made.",
              "- Citation support is per claim and per cited authoritative chunk. Uncited support only makes",
              "  citation repair eligible; it never validates the original citation.",
              "- No private text, Ollama, external inference, or private evaluation was used.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    # Must be set before importing/constructing Sentence Transformers.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    started = time.perf_counter()
    try:
        model = SentenceTransformersCrossEncoderModel()
        result = measure_experiment(CrossEncoderSupportScorer(model))
        result["elapsed_seconds"] = time.perf_counter() - started
        if args.report:
            args.report.write_text(render_report(result), encoding="utf-8")
        print(json.dumps({key: value for key, value in result.items() if key != "threshold_sweep"}, indent=2))
    except Exception:
        print("Synthetic cross-encoder experiment failed locally; no content was emitted.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
