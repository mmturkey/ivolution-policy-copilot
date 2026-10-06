"""Local metadata-only gold audit; no retrieval, models, or benchmark execution."""

import json
from pathlib import Path
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.benchmark import load_benchmark_jsonl, load_document_chunks_jsonl
from app.evaluation.boilerplate_gold_audit import audit_gold_evidence
from scripts.diagnose_tail_chunks import SafeArgumentParser


def main(argv=None):
    parser = SafeArgumentParser(description="Audit structural-filter/gold overlap; print IDs and counts only.")
    parser.add_argument("--benchmark", type=Path, default=PROJECT_ROOT / "evaluation/private/benchmark.jsonl")
    parser.add_argument("--chunks-file", type=Path, default=PROJECT_ROOT / "evaluation/private/real_chunks.jsonl")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "evaluation/private/boilerplate_gold_audit.txt")
    args = parser.parse_args(argv)
    try:
        root, output = PROJECT_ROOT.resolve(), args.output.resolve()
        if not output.is_relative_to(root / "evaluation/private") or output.suffix.lower() != ".txt":
            raise ValueError("Private TXT output required.")
        ignored = subprocess.run(["git", "-C", str(root), "check-ignore", "--quiet", "--", str(output)],
                                 capture_output=True, check=False)
        if ignored.returncode != 0:
            raise ValueError("Ignored and untracked output required.")
        report = audit_gold_evidence(load_benchmark_jsonl(args.benchmark),
                                     load_document_chunks_jsonl(args.chunks_file))
        rendered = "\n".join(json.dumps(row, ensure_ascii=True) for row in [*report["overlaps"], report["aggregate"]]) + "\n"
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="") as stream:
            stream.write(rendered)
    except FileExistsError:
        print('{"status":"failed","reason":"audit_output_exists_no_overwrite"}', file=sys.stderr)
        return 1
    except Exception:
        print('{"status":"failed","reason":"invalid_audit_inputs_or_output"}', file=sys.stderr)
        return 1
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
