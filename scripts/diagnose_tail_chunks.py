"""Print allowlisted tail metadata and counts only. No retrieval or generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import load_document_chunks_jsonl
from app.evaluation.tail_chunks import diagnose_tail_chunks


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default message can echo untrusted argument values/paths.
        self.exit(2, '{"status":"failed","reason":"invalid_arguments"}\n')


def main(argv=None) -> int:
    parser = SafeArgumentParser(description="Local tail-chunk metadata/statistics only; no chunk text.")
    parser.add_argument("--chunks-file", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = diagnose_tail_chunks(load_document_chunks_jsonl(args.chunks_file))
    except Exception:
        print(json.dumps({"status": "failed", "reason": "invalid_chunks_or_diagnostic_failure"}), file=sys.stderr)
        return 1
    for row in report["rows"]:
        print(json.dumps({"record_type": "tail_chunk", **row}, ensure_ascii=True))
    print(json.dumps({"record_type": "aggregate", **report["aggregate"]}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
