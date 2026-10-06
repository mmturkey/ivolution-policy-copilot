import csv
import json
from pathlib import Path
import subprocess

import pytest

from app.evaluation.manual_boilerplate import (
    COLUMNS, ReviewError, apply_review, export_review, load_review, review_counts,
)
from app.ingestion.documents import DocumentChunk
from app.retrieval import BM25Retriever, DenseRetriever
from app.retrieval.candidate_filter import CandidateFilteringRetriever
from scripts import evaluate_benchmark as benchmark
from scripts import export_boilerplate_review as exporter
from scripts import evaluate_manual_boilerplate_review as validator


@pytest.fixture
def project(tmp_path):
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True, capture_output=True)
    (tmp_path / ".gitignore").write_text("evaluation/private/**\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def chunks():
    return [DocumentChunk(chunk_id=f"synthetic-{index}", text=text,
                          source_filename="synthetic.pdf", source_path="synthetic://policy",
                          page_numbers=[index], section_path=["Policy"] if index == 1 else [],
                          metadata={"chunk_index": index})
            for index, text in enumerate(["Employees receive 24 days of annual leave.",
                                          "Synthetic unrecognized imprint", "Synthetic ledger marker"], 1)]


def complete(path, decisions=("REMOVE", "KEEP")):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row, decision in zip(rows, decisions, strict=True):
        row["manual_decision"] = decision
    write_rows(path, rows)
    return rows


def write_rows(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def test_export_only_current_candidates_and_git_ignored(project, chunks):
    path = project / "evaluation/private/boilerplate_review.csv"
    assert export_review(chunks, path, project_root=project) == 2
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == list(COLUMNS)
        rows = list(reader)
    assert [row["chunk_id"] for row in rows] == ["synthetic-2", "synthetic-3"]
    assert [row["chunk_text"] for row in rows] == [chunk.text for chunk in chunks[1:]]
    assert [row["distance_from_document_end"] for row in rows] == ["1", "0"]
    assert all(row["manual_decision"] == "" for row in rows)
    assert subprocess.run(["git", "-C", str(project), "check-ignore", "--quiet", str(path)]).returncode == 0


def test_full_multiline_unicode_text_preserved_for_existing_exclusion(project, chunks):
    chunks[1].text = 'Synthetic Arabic \u0633\u0631\u064a, "quoted"\nsecond line\r\nthird line'
    chunks[1].metadata.update(retrieval_excluded=True, retrieval_exclusion_reason="synthetic_prior_flag")
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["chunk_text"] == chunks[1].text


def test_non_tail_arabic_content_exclusion_is_also_exported(project):
    records = [DocumentChunk(chunk_id=f"synthetic-ar-{index}", text=text,
                             source_filename="synthetic-ar.pdf", source_path="synthetic://ar",
                             metadata={"chunk_index": index, "language": "ar"})
               for index, text in enumerate(["\u0633\u0631\u064a", *["\u064a\u062c\u0628 \u062d\u0641\u0638 \u0627\u0644\u0625\u064a\u0635\u0627\u0644\u0627\u062a."] * 4], 1)]
    path = project / "evaluation/private/boilerplate_review.csv"
    assert export_review(records, path, project_root=project) == 1
    with path.open(encoding="utf-8-sig", newline="") as stream:
        assert next(csv.DictReader(stream))["distance_from_document_end"] == "4"


def test_export_refuses_overwrite_or_non_private_output(project, chunks):
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    complete(path)
    before = path.read_bytes()
    with pytest.raises(ReviewError, match="review_already_exists"):
        export_review(chunks, path, project_root=project)
    assert path.read_bytes() == before
    with pytest.raises(ReviewError, match="output_must_be_private_csv"):
        export_review(chunks, project / "public.csv", project_root=project)


def test_export_requires_git_ignore(project, chunks):
    (project / ".gitignore").write_text("", encoding="utf-8")
    with pytest.raises(ReviewError, match="output_must_be_git_ignored"):
        export_review(chunks, project / "evaluation/private/boilerplate_review.csv", project_root=project)


def test_incomplete_review_stops_with_counts(project, chunks):
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    with pytest.raises(ReviewError, match="incomplete_review") as error:
        load_review(path)
    assert error.value.counts["unreviewed_count"] == 2


@pytest.mark.parametrize("decisions,reason", [
    (("remove", "KEEP"), "invalid_manual_decision"),
    (("REMOVE", "maybe"), "invalid_manual_decision"),
    (("REMOVE", "   "), "incomplete_review"),
])
def test_invalid_decisions_are_rejected(project, chunks, decisions, reason):
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    complete(path, decisions)
    with pytest.raises(ReviewError, match=reason):
        load_review(path)


def test_counts_and_expected_number(project, chunks):
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    complete(path, (" REMOVE ", "KEEP"))
    rows = load_review(path, expected_count=2)
    assert review_counts(rows) == {"reviewed_chunk_count": 2, "manually_removed_count": 1,
                                  "manually_kept_count": 1, "unreviewed_count": 0}
    with pytest.raises(ReviewError, match="review_row_count_mismatch"):
        load_review(path, expected_count=95)


def test_manual_decisions_preserve_raw_metadata_and_both_indexes(project, chunks):
    import numpy as np

    class Embedding:
        def encode(self, texts):
            return np.ones((len(texts), 2), dtype=np.float32)

    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    complete(path)
    before = [chunk.model_dump() for chunk in chunks]
    applied = apply_review(chunks, load_review(path))
    assert [chunk.model_dump() for chunk in chunks] == before
    for original, indexed in zip(chunks, applied, strict=True):
        assert original.model_dump(exclude={"metadata"}) == indexed.model_dump(exclude={"metadata"})
    bm25, dense = BM25Retriever(chunks), DenseRetriever(chunks, embedding_model=Embedding())
    assert len(bm25.chunks) == len(dense.chunks) == 3
    excluded = {chunk.chunk_id for chunk in applied if chunk.metadata["retrieval_excluded"]}
    for retriever in (bm25, dense):
        filtered = CandidateFilteringRetriever(retriever, excluded, max_candidates=3)
        assert {result.chunk_id for result in filtered.search("leave", top_k=3)} == {"synthetic-1", "synthetic-3"}


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "foreign", "text", "filename"])
def test_stale_or_incomplete_inventory_rejected(project, chunks, mutation):
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    rows = complete(path)
    if mutation == "duplicate":
        rows[1]["chunk_id"] = rows[0]["chunk_id"]
    elif mutation == "missing":
        rows.pop()
    elif mutation == "foreign":
        rows[0]["chunk_id"] = "synthetic-foreign"
    elif mutation == "text":
        rows[0]["chunk_text"] = "Changed synthetic text"
    else:
        rows[0]["source_filename"] = "changed-synthetic.pdf"
    with pytest.raises(ReviewError):
        apply_review(chunks, rows)


def test_cli_privacy_and_blank_validation(project, chunks, monkeypatch, capsys):
    monkeypatch.setattr(exporter, "PROJECT_ROOT", project)
    source = project / "synthetic.jsonl"
    source.write_text("\n".join(chunk.model_dump_json() for chunk in chunks), encoding="utf-8")
    path = project / "evaluation/private/boilerplate_review.csv"
    assert exporter.main(["--chunks-file", str(source), "--output", str(path)]) == 0
    assert validator.main(["--review-file", str(path), "--expected-count", "2"]) == 1
    output = capsys.readouterr()
    assert json.loads(output.err)["reason"] == "incomplete_review_fill_all_blank_decisions"
    for value in [str(source), str(path), chunks[1].text, chunks[1].chunk_id, chunks[1].source_filename]:
        assert value not in output.out + output.err
    complete(path)
    assert validator.main(["--review-file", str(path), "--chunks-file", str(source), "--expected-count", "2"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["indexed_chunk_count"] == 3
    assert summary["retrieval_eligible_chunk_count"] == 2


def test_retrieval_only_benchmark_with_manual_review(project, chunks, monkeypatch):
    path = project / "evaluation/private/boilerplate_review.csv"
    export_review(chunks, path, project_root=project)
    complete(path)
    source = project / "synthetic.jsonl"
    source.write_text("\n".join(chunk.model_dump_json() for chunk in chunks), encoding="utf-8")
    cases = project / "synthetic-benchmark.jsonl"
    cases.write_text(json.dumps({"id": "synthetic-case", "category": "factual", "question": "Annual leave days?",
                                 "required_chunk_ids": ["synthetic-1"]}), encoding="utf-8")
    monkeypatch.setattr(benchmark, "write_private_results", lambda *_args, **_kwargs: None)
    def forbidden(*_args, **_kwargs):
        pytest.fail("No ingestion or generation for this experiment")
    monkeypatch.setattr(benchmark, "ingest_pdfs", forbidden)
    monkeypatch.setattr(benchmark, "_build_ollama_generator", forbidden)
    args = benchmark.parse_args(["--benchmark", str(cases), "--chunks-file", str(source),
                                "--manual-boilerplate-review", str(path), "--retrieval-config", "bm25"])
    result = benchmark.run(args)
    counts = result["indexing"]
    assert [counts[key] for key in ("raw_chunk_count", "manually_removed_count", "manually_kept_count", "indexed_chunk_count")] == [3, 1, 1, 3]
    assert result["retrieval_metrics"]["bm25"]["hit@1"] == 1.0


def test_automatic_and_manual_options_mutually_exclusive():
    with pytest.raises(SystemExit):
        benchmark.parse_args(["--filter-boilerplate", "--manual-boilerplate-review", "synthetic.csv"])


def test_manual_mode_rejects_generation_and_ingestion_inputs():
    for options in (["--mode", "full", "--chunks-file", "synthetic.jsonl"], ["--source-dir", "synthetic"]):
        args = benchmark.parse_args(["--manual-boilerplate-review", "synthetic.csv", *options])
        with pytest.raises(ValueError, match="retrieval-only"):
            benchmark.run(args)
