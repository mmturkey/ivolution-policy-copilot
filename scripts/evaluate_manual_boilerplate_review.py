"""Validate local decisions, optionally binding them to current chunks; no benchmark."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import load_document_chunks_jsonl
from app.evaluation.manual_boilerplate import ReviewError, apply_review, load_review, review_counts
from scripts.diagnose_tail_chunks import SafeArgumentParser


def main(argv=None):
    parser = SafeArgumentParser(description="Validate all private manual decisions without printing content.")
    parser.add_argument("--review-file", type=Path, default=PROJECT_ROOT / "evaluation/private/boilerplate_review.csv")
    parser.add_argument("--expected-count", type=int)
    parser.add_argument("--chunks-file", type=Path, help="Also check review against current chunks; no retrieval.")
    args = parser.parse_args(argv)
    try:
        rows = load_review(args.review_file, expected_count=args.expected_count)
        counts = review_counts(rows)
        if args.chunks_file:
            chunks = load_document_chunks_jsonl(args.chunks_file)
            apply_review(chunks, rows)
            counts.update(raw_chunk_count=len(chunks), indexed_chunk_count=len(chunks),
                          retrieval_eligible_chunk_count=len(chunks) - counts["manually_removed_count"])
    except ReviewError as exc:
        print(json.dumps({"status": "failed", "reason": exc.reason, **exc.counts}), file=sys.stderr)
        return 1
    except Exception:
        print('{"status":"failed","reason":"review_validation_failed"}', file=sys.stderr)
        return 1
    print(json.dumps({"status": "validated", **counts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
