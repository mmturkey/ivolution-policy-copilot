import numpy as np
import pytest

from app.generation.authority import DocumentAuthorityCatalog
from app.ingestion.documents import DocumentChunk
from app.retrieval import BM25Retriever, DenseRetriever
from app.retrieval.boilerplate import mark_boilerplate, retrieval_index_chunks
from app.retrieval.synthetic_boilerplate import build_footer_experiment
from scripts import evaluate_benchmark as cli
from scripts.evaluate_boilerplate import compare


def make_chunks(texts, **updates):
    return [DocumentChunk(chunk_id=f"synthetic-{index}", text=text,
                          source_filename="synthetic.pdf", source_path="synthetic://document.pdf",
                          page_numbers=[index], section_path=[],
                          metadata={"chunk_index": index}, **updates)
            for index, text in enumerate(texts, 1)]


class RecordingEmbedding:
    def __init__(self):
        self.calls = []

    def encode(self, texts):
        self.calls.append(list(texts))
        return np.array([[1.0, float("leave" in text.lower())] for text in texts], dtype=np.float32)


@pytest.mark.parametrize("footers", [
    ["Confidential", "Page 4 of 4"],
    ["Internal use only", "Contact: help@example.invalid", "Printed copies are uncontrolled."],
])
def test_two_or_three_english_tail_footers(footers):
    raw = make_chunks(["Employees receive 24 days of annual leave.", *footers])
    raw[0].section_path = ["Annual leave"]
    marked = mark_boilerplate(raw)
    assert len(marked) == len(raw)
    assert len(retrieval_index_chunks(marked)) == 1
    assert all(chunk.metadata["retrieval_exclusion_reason"] == "tail_boilerplate" for chunk in marked[1:])
    assert all("retrieval_excluded" not in chunk.metadata for chunk in raw)


@pytest.mark.parametrize("text", [
    "Employees receive 24 days of annual leave.", "Manager approval is required.",
    "Confidential\nEmployees must retain receipts.",
    "Page 5 of 5\nExceptions require director approval.",
    "Contact HR for approval.", "Safety first.",
    "| Destination | Rate |\n| North | 80 credits |",
    "Version: 2\nEffective: 2025-01-01\nOwner: HR\nConfidential",
    "Employees receive 3 credits if travel exceeds 2 days.",
    "Document control requires retention for 7 years.",
    "Confidential\nInternal use only\nNo reimbursement for personal travel.",
])
def test_substantive_short_table_condition_and_authority_tail_retained(text):
    raw = make_chunks(["Synthetic English policy.", text])
    for record in raw:
        record.section_path = ["Synthetic policy"]
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == len(raw)


def test_structured_table_protected_even_when_text_is_footer_like():
    raw = make_chunks(["Synthetic English document.", "Page 3 of 3"])
    raw[0].section_path = ["Synthetic document"]
    raw[-1].metadata["tables"] = [{"headers": ["Page"], "rows": [[3]]}]
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == 2


def test_structured_authority_metadata_protected_in_tail():
    raw = make_chunks(["Synthetic English document.", "Confidential"])
    raw[0].section_path = ["Synthetic document"]
    raw[-1].metadata["document_metadata"] = {"version": "2", "effective_date": "2025-01-01"}
    marked = mark_boilerplate(raw)
    assert len(retrieval_index_chunks(marked)) == 2
    assert DocumentAuthorityCatalog(marked).metadata == DocumentAuthorityCatalog(raw).metadata


def test_repeated_short_legitimate_tail_is_not_a_footer():
    raw = make_chunks(["Synthetic English policy.", "Wear goggles.", "Wear goggles."])
    for record in raw:
        record.section_path = ["Safety rules"]
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == 3


def test_arabic_content_detection_not_position():
    raw, _, _ = build_footer_experiment()
    arabic = [chunk for chunk in raw if chunk.metadata.get("language") == "ar"]
    marked = mark_boilerplate(arabic)
    assert marked[0].metadata["retrieval_exclusion_reason"] == "content_boilerplate"
    assert [chunk.chunk_id for chunk in retrieval_index_chunks(marked)] == [chunk.chunk_id for chunk in arabic[1:]]


def test_arabic_mixed_rule_and_footer_retained():
    raw = make_chunks(["\u0633\u0631\u064a\n\u064a\u062c\u0628 \u0627\u0631\u062a\u062f\u0627\u0621 \u0646\u0638\u0627\u0631\u0627\u062a \u0627\u0644\u0633\u0644\u0627\u0645\u0629."])
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == 1


def test_arabic_language_metadata_and_page_number_footer():
    raw = make_chunks(["Page 1 of 2", "Keep receipts."])
    for chunk in raw:
        chunk.metadata["language"] = "ar"
    assert mark_boilerplate(raw)[0].metadata["retrieval_exclusion_reason"] == "content_boilerplate"


def test_unknown_language_retained():
    raw = make_chunks(["\u8bf7\u4fdd\u7559\u6536\u636e", "Confidential"])
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == 2


def test_english_footer_outside_last_three_retained_and_explicit_order_used():
    raw = make_chunks(["Confidential", "Policy introduction.", "First rule.", "Last rule.", "Page 4 of 4"])
    marked = mark_boilerplate(list(reversed(raw)))
    assert marked[-1].metadata.get("retrieval_excluded") is not True
    assert marked[0].metadata["retrieval_excluded"] is True


def test_metadata_provenance_raw_records_and_authority_catalog_unchanged():
    raw = make_chunks(["Document: Synthetic Leave\nVersion: 2\nEffective: 2025-01-01\nOwner: HR",
                       "Employees receive 24 days of annual leave.", "Confidential"])
    raw[-1].metadata["extra"] = {"synthetic": True}
    marked = mark_boilerplate(raw)
    assert DocumentAuthorityCatalog(marked).metadata == DocumentAuthorityCatalog(raw).metadata
    assert len(marked) == len(raw)
    for before, after in zip(raw, marked, strict=True):
        before_dump, after_dump = before.model_dump(), after.model_dump()
        before_dump.pop("metadata")
        after_dump.pop("metadata")
        assert before_dump == after_dump
        assert all(after.metadata[key] == value for key, value in before.metadata.items())
    assert mark_boilerplate(marked) == marked


def test_explicit_flags_excluded_from_both_indexes_without_encoding():
    raw = make_chunks(["Employees receive annual leave.", "Confidential", "Page 3 of 3"])
    raw[0].section_path = ["Annual leave"]
    marked = mark_boilerplate(raw)
    embedding = RecordingEmbedding()
    bm25 = BM25Retriever(retrieval_index_chunks(marked))
    dense = DenseRetriever(retrieval_index_chunks(marked), embedding_model=embedding)
    assert len(bm25.chunks) == len(dense.chunks) == 1
    assert len(embedding.calls[0]) == 1
    assert all(result.chunk_id == raw[0].chunk_id for result in bm25.search("leave", top_k=10))
    assert all(result.chunk_id == raw[0].chunk_id for result in dense.search("leave", top_k=10))
    assert len(raw) == len(marked) == 3


def test_empty_and_all_excluded_indexes():
    assert mark_boilerplate([]) == []
    marked = mark_boilerplate(make_chunks(["Confidential"]))
    embedding = RecordingEmbedding()
    assert BM25Retriever(retrieval_index_chunks(marked)).search("leave") == []
    assert DenseRetriever(retrieval_index_chunks(marked), embedding_model=embedding).search("leave") == []
    assert embedding.calls == []


def test_only_boolean_true_is_exclusion_and_existing_reason_preserved():
    raw = make_chunks(["Policy introduction.", "Confidential"])
    raw[0].section_path = ["Introduction"]
    raw[0].metadata["retrieval_excluded"] = "false"
    raw[1].metadata.update(retrieval_excluded=True, retrieval_exclusion_reason="existing")
    marked = mark_boilerplate(raw)
    assert len(retrieval_index_chunks(marked)) == 1
    assert marked[1].metadata["retrieval_exclusion_reason"] == "existing"


def test_synthetic_ground_truth_has_no_accidental_substantive_exclusions():
    chunks, _, noise = build_footer_experiment()
    marked = mark_boilerplate(chunks)
    excluded = {chunk.chunk_id for chunk in marked if chunk.metadata.get("retrieval_excluded") is True}
    assert excluded == noise
    assert len(chunks) == len(marked) == 35


def test_benchmark_opt_in_and_reuse_path(tmp_path, monkeypatch):
    chunks, cases, _ = build_footer_experiment()
    chunk_file, benchmark_file = tmp_path / "chunks.jsonl", tmp_path / "benchmark.jsonl"
    chunk_file.write_text("\n".join(chunk.model_dump_json() for chunk in chunks), encoding="utf-8")
    benchmark_file.write_text("\n".join(case.model_dump_json() for case in cases), encoding="utf-8")
    monkeypatch.setattr(cli, "write_private_results", lambda *_args, **_kwargs: None)
    def forbidden(*_args, **_kwargs):
        pytest.fail("No ingestion or generation is permitted for this experiment")
    monkeypatch.setattr(cli, "ingest_pdfs", forbidden)
    monkeypatch.setattr(cli, "_build_ollama_generator", forbidden)
    options = ["--benchmark", str(benchmark_file), "--chunks-file", str(chunk_file),
               "--mode", "retrieval", "--retrieval-config", "bm25"]
    baseline = cli.run(cli.parse_args(options))
    filtered = cli.run(cli.parse_args([*options, "--filter-boilerplate"]))
    assert baseline["indexing"]["boilerplate_filter_enabled"] is False
    assert baseline["indexing"]["indexed_chunk_count"] == 35
    assert filtered["indexing"]["indexed_chunk_count"] == 35
    assert filtered["indexing"]["boilerplate_chunk_count"] == 17
    assert filtered["indexing"]["raw_chunk_count"] == 35
    assert "hit@10" in filtered["retrieval_metrics"]["bm25"]


def test_synthetic_ab_metrics_are_deterministic_and_preserve_all_raw_records():
    class TokenScorer:
        def predict(self, pairs):
            return [len(set(question.lower().split()) & set(text.lower().split())) for question, text in pairs]
    reports = [compare(RecordingEmbedding(), TokenScorer()) for _ in range(2)]
    for report in reports:
        assert report["synthetic_cases"] == 10
        assert report["variants"]["baseline"]["indexed_chunk_count"] == 35
        assert report["variants"]["pre_index"]["indexed_chunk_count"] == 18
        assert report["variants"]["pre_index"]["noise_reduction"] == 1.0
        assert report["variants"]["pre_index"]["accidental_substantive_exclusions"] == 0
        assert report["variants"]["post_retrieval"]["indexed_chunk_count"] == 35
        assert all(metrics["noise_results@10"] == 0 for metrics in report["variants"]["post_retrieval"]["retrieval"].values())
    for variant in ("baseline", "pre_index", "post_retrieval"):
        for configuration in ("bm25", "dense", "rrf", "rrf_rerank"):
            metrics = [report["variants"][variant]["retrieval"][configuration] for report in reports]
            keys = [key for key in metrics[0] if "latency" not in key]
            assert {key: metrics[0][key] for key in keys} == {key: metrics[1][key] for key in keys}


def test_repeated_structural_tail_shape_without_known_phrases():
    tails = ["Synthetic imprint " + "a" * 50, "Synthetic contact " + "b" * 34, "Archive marker 17"]
    assert [len(text) for text in tails] == [68, 52, 17]
    records = []
    for document in ("synthetic-a", "synthetic-b"):
        group = make_chunks(["A substantive introduction. " * 10, *tails])
        for record in group:
            record.source_filename = document + ".pdf"
            record.source_path = "synthetic://" + document
            record.chunk_id = document + record.chunk_id
        records.extend(group)
    marked = mark_boilerplate(records)
    assert len(marked) == len(records) == 8
    assert len(retrieval_index_chunks(marked)) == 2
    assert sum(record.metadata.get("retrieval_exclusion_reason") == "tail_boilerplate" for record in marked) == 6


@pytest.mark.parametrize("text,metadata,headings", [
    ("A substantive final section. " * 10, {}, []),
    ("Keep receipts.", {}, ["Travel reimbursement"]),
    ("# Safety instructions", {}, []),
    ("Rule one.\nRule two.", {}, []),
    ("Version: 3", {}, []),
    ("This policy supersedes the old policy.", {}, []),
    ("Synthetic authority", {"metadata_only": True}, []),
    ("Synthetic header", {"header_only": True}, []),
    ("a " * 13, {}, []),
    ("x" * 81, {}, []),
])
def test_structural_protection_guards(text, metadata, headings):
    raw = make_chunks([text])
    raw[0].metadata.update(metadata)
    raw[0].section_path = headings
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == 1


def test_exact_character_and_word_limits_and_nonblank_line_count():
    raw = make_chunks(["a " * 11 + "b" * 58])
    assert len(raw[0].text) == 80
    assert mark_boilerplate(raw)[0].metadata["retrieval_excluded"] is True
    raw = make_chunks(["\nShort imprint\n\n"])
    assert mark_boilerplate(raw)[0].metadata["retrieval_excluded"] is True


def test_uncontextualized_short_rule_is_a_known_structural_false_positive_risk():
    # Size/shape cannot establish semantics; keep this limitation visible, not hidden.
    raw = make_chunks(["Wear goggles."])
    assert mark_boilerplate(raw)[0].metadata["retrieval_excluded"] is True


@pytest.mark.parametrize("language", ["ar", "arabic"])
def test_short_english_looking_tail_in_arabic_document_retained(language):
    raw = make_chunks(["Short imprint"])
    raw[0].metadata["language"] = language
    assert len(retrieval_index_chunks(mark_boilerplate(raw))) == 1


def test_unknown_language_short_tail_retained():
    assert len(retrieval_index_chunks(mark_boilerplate(make_chunks(["12345"])))) == 1
