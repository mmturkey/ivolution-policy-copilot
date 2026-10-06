import json
import subprocess

import pytest

from app.evaluation.benchmark import BenchmarkCase
from app.evaluation.boilerplate_gold_audit import audit_gold_evidence
from app.ingestion.documents import DocumentChunk
from scripts import audit_boilerplate_gold as cli


@pytest.fixture
def inputs():
    chunks = [DocumentChunk(chunk_id=f"synthetic-{index}", text=text,
                            source_filename="synthetic.pdf", source_path="synthetic://policy",
                            section_path=["Policy"] if index == 1 else [], metadata={"chunk_index": index})
              for index, text in enumerate(["SYNTHETIC_CONTENT_SECRET Policy text.",
                                            "SYNTHETIC_IMPRINT_SECRET", "SYNTHETIC_FOOTER_SECRET"], 1)]
    cases = [BenchmarkCase(id="S002", category="factual", question="SYNTHETIC_QUESTION_SECRET",
                           reference_answer="SYNTHETIC_ANSWER_SECRET", notes="SYNTHETIC_NOTES_SECRET",
                           required_chunk_ids=["synthetic-2"], acceptable_chunk_ids=["synthetic-3"]),
             BenchmarkCase(id="S001", category="factual", question="SYNTHETIC_QUESTION_SECRET",
                           required_chunk_ids=["synthetic-1", "synthetic-2"]),
             BenchmarkCase(id="S003", category="out_of_corpus", question="SYNTHETIC_QUESTION_SECRET",
                           answerable=False, expected_status="refused")]
    return cases, chunks


def test_required_acceptable_overlap_determinism_unique_counts_and_no_mutation(inputs):
    cases, chunks = inputs
    before = [item.model_dump() for item in [*cases, *chunks]]
    report = audit_gold_evidence(cases, chunks)
    assert report["overlaps"] == [
        {"case_id": "S001", "overlap_type": "required", "overlapping_chunk_ids": ["synthetic-2"], "overlapping_chunk_count": 1},
        {"case_id": "S002", "overlap_type": "required", "overlapping_chunk_ids": ["synthetic-2"], "overlapping_chunk_count": 1},
        {"case_id": "S002", "overlap_type": "acceptable", "overlapping_chunk_ids": ["synthetic-3"], "overlapping_chunk_count": 1},
    ]
    assert report["aggregate"] == {"affected_benchmark_cases": 2, "required_gold_chunks_filtered": 1,
                                   "acceptable_gold_chunks_filtered": 1}
    assert report == audit_gold_evidence(list(reversed(cases)), chunks)
    assert before == [item.model_dump() for item in [*cases, *chunks]]
    output = json.dumps(report)
    assert "SECRET" not in output
    assert "synthetic.pdf" not in output
    assert "synthetic://policy" not in output


def test_empty_overlap_and_missing_gold(inputs):
    cases, chunks = inputs
    for chunk in chunks:
        chunk.section_path = ["Meaningful policy section"]
    report = audit_gold_evidence(cases, chunks)
    assert report["overlaps"] == []
    assert all(value == 0 for value in report["aggregate"].values())
    with pytest.raises(ValueError, match="missing chunks"):
        audit_gold_evidence(cases, chunks[:1])


def prepare(tmp_path, inputs, monkeypatch):
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True, capture_output=True)
    (tmp_path / ".gitignore").write_text("evaluation/private/**\n", encoding="utf-8")
    private = tmp_path / "evaluation/private"
    private.mkdir(parents=True)
    cases, chunks = inputs
    benchmark, source = private / "benchmark.jsonl", private / "real_chunks.jsonl"
    benchmark.write_text("\n".join(case.model_dump_json() for case in cases), encoding="utf-8")
    source.write_text("\n".join(chunk.model_dump_json() for chunk in chunks), encoding="utf-8")
    monkeypatch.setattr(cli, "PROJECT_ROOT", tmp_path)
    return benchmark, source, private / "boilerplate_gold_audit.txt"


def test_cli_private_file_exactly_matches_safe_console_and_inputs_unchanged(tmp_path, inputs, monkeypatch, capsys):
    benchmark, source, output = prepare(tmp_path, inputs, monkeypatch)
    originals = [benchmark.read_bytes(), source.read_bytes()]
    assert cli.main([]) == 0
    console = capsys.readouterr()
    assert console.err == ""
    assert output.read_text(encoding="utf-8") == console.out
    assert "SECRET" not in console.out
    assert str(tmp_path) not in console.out
    assert "synthetic.pdf" not in console.out
    assert originals == [benchmark.read_bytes(), source.read_bytes()]
    assert subprocess.run(["git", "-C", str(tmp_path), "check-ignore", "--quiet", str(output)]).returncode == 0
    saved = output.read_bytes()
    assert cli.main([]) == 1
    assert json.loads(capsys.readouterr().err)["reason"] == "audit_output_exists_no_overwrite"
    assert output.read_bytes() == saved


def test_invalid_inputs_and_public_output_errors_do_not_leak(tmp_path, inputs, monkeypatch, capsys):
    benchmark, _, _ = prepare(tmp_path, inputs, monkeypatch)
    benchmark.write_text("SYNTHETIC_MALFORMED_SECRET", encoding="utf-8")
    assert cli.main([]) == 1
    assert cli.main(["--output", str(tmp_path / "public.txt")]) == 1
    console = capsys.readouterr()
    assert "SECRET" not in console.out + console.err
    assert str(tmp_path) not in console.out + console.err
    assert console.out == ""


def test_unignored_output_refused(tmp_path, inputs, monkeypatch, capsys):
    _, _, output = prepare(tmp_path, inputs, monkeypatch)
    (tmp_path / ".gitignore").write_text("", encoding="utf-8")
    assert cli.main([]) == 1
    assert not output.exists()
    assert json.loads(capsys.readouterr().err)["reason"] == "invalid_audit_inputs_or_output"
