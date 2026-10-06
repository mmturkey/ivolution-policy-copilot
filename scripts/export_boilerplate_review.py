"""Export private review text to an ignored local CSV, never console."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import load_document_chunks_jsonl
from app.evaluation.manual_boilerplate import ReviewError, export_review
from scripts.diagnose_tail_chunks import SafeArgumentParser


def main(argv=None):
    parser = SafeArgumentParser(description="Export excluded chunks to a local private CSV. Never prints text.")
    parser.add_argument("--chunks-file", type=Path, default=PROJECT_ROOT / "evaluation/private/real_chunks.jsonl")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "evaluation/private/boilerplate_review.csv")
    args = parser.parse_args(argv)
    try:
        count = export_review(load_document_chunks_jsonl(args.chunks_file), args.output, project_root=PROJECT_ROOT)
    except ReviewError as exc:
        print(json.dumps({"status": "failed", "reason": exc.reason}), file=sys.stderr)
        return 1
    except Exception:
        print('{"status":"failed","reason":"export_failed"}', file=sys.stderr)
        return 1
    print(json.dumps({"status": "exported", "review_chunk_count": count}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
