import json
from dataclasses import asdict

import pytest

from app.evaluation import BenchmarkCase
from app.ingestion import DocumentChunk
from app.retrieval import BM25Retriever
from app.retrieval.models import RetrievalResult
from app.generation.grounding import assess_grounding, diagnose_claim_grounding
from scripts.diagnose_generation import diagnose_cases, parse_args, select_cases


def test_diagnostics_allowlist_does_not_expose_content_paths_or_model_reason():
    chunk = DocumentChunk(chunk_id="synthetic-rule-0002", text="Employees receive 24 annual leave days.", source_filename="SYNTHETIC-PRIVATE-FILENAME.pdf", source_path="SYNTHETIC-PRIVATE-PATH")
    case = BenchmarkCase(id="SYN001", category="factual", question="SYNTHETIC-PRIVATE-QUESTION annual leave?", required_chunk_ids=[chunk.chunk_id], reference_answer="SYNTHETIC-PRIVATE-REFERENCE", notes="SYNTHETIC-PRIVATE-NOTE")
    class Generator:
        def generate(self, prompt):
            return json.dumps({"status": "answered", "answer": chunk.text, "citation_chunk_ids": [chunk.chunk_id], "reason": "SYNTHETIC-PRIVATE-MODEL-REASON"})
    [record] = diagnose_cases([case], [chunk], BM25Retriever([chunk]), generation_mode="freeform", generator=Generator())
    output = json.dumps(record)
    assert "SYNTHETIC-PRIVATE" not in output
    assert chunk.text not in output
    assert "24" not in {str(value) for key, value in record.items() if key != "seconds"}
    assert record["actual_status"] == "answered"
    assert record["generation_calls"] == 1
    assert record["grounding_reason"] == "supported"


def test_authority_diagnostics_do_not_require_generation():
    chunk = DocumentChunk(chunk_id="synthetic-0002", text="Employees receive annual leave.", source_filename="synthetic.pdf", source_path="synthetic.pdf")
    case = BenchmarkCase(id="SYN002", category="factual", question="Annual leave?", required_chunk_ids=[chunk.chunk_id])
    [record] = diagnose_cases([case], [chunk], BM25Retriever([chunk]), generation_mode="freeform")
    assert "generation_calls" not in record
    assert record["selected_chunk_ids"] == [chunk.chunk_id]


def test_authority_diagnostic_reports_filtered_post_authority_evidence():
    chunks = []
    for source, title, value in [
        ("SYN-101_Leave_Policy", "Synthetic Leave Policy (Current)", 24),
        ("SYN-202_Leave_Policy_superseded", "Synthetic Leave Policy (Previous Edition)", 21),
    ]:
        for index, text in enumerate([f"Document: {title}", f"Employees receive {value} annual leave days."], 1):
            chunks.append(DocumentChunk(chunk_id=f"{source}-{index:04d}", text=text, source_filename=f"{source}.pdf", source_path=f"synthetic://{source}.pdf"))
    class ContentRetriever:
        def search(self, query, *, top_k=5):
            from app.retrieval.models import RetrievalResult
            return [RetrievalResult(rank=index, score=1, chunk_id=chunk.chunk_id, chunk=chunk) for index, chunk in enumerate([chunks[1], chunks[3]], 1)]
    case = BenchmarkCase(id="SYN003", category="versioned", question="Current leave days?", required_chunk_ids=[chunks[1].chunk_id])
    [record] = diagnose_cases([case], chunks, ContentRetriever(), generation_mode="freeform")
    assert record["retrieved_count"] == 2
    assert record["authority_status"] == "selected"
    assert record["authority_reason"] == "filename_supersession"
    assert record["selected_chunk_ids"] == [chunks[1].chunk_id]
    assert "generation_calls" not in record


def grounding_evidence(text, chunk_id="synthetic-0002"):
    chunk = DocumentChunk(chunk_id=chunk_id, text=text, source_filename="SYNTHETIC-SECRET-FILENAME.pdf", source_path="SYNTHETIC-SECRET-PATH", section_path=["SYNTHETIC-SECRET-SECTION"])
    return RetrievalResult(chunk_id=chunk.chunk_id, chunk=chunk, rank=1, score=1)


def test_below_threshold_paraphrase_diagnostic_does_not_change_support():
    item = grounding_evidence("Employees receive annual leave.")
    answer = "Staff obtain annual vacation."
    before = assess_grounding(answer, [item.chunk_id], [item])
    [diagnostic] = diagnose_claim_grounding(answer, [item.chunk_id], [item])
    after = assess_grounding(answer, [item.chunk_id], [item])
    assert before == after
    assert not before.supported
    assert diagnostic.support_reason == "insufficient_claim_support"
    assert diagnostic.cited.lexical_score == 0.25
    assert not diagnostic.cited.lexical_pass
    assert diagnostic.cited.numeric_consistent
    assert diagnostic.cited.date_unit_consistent
    assert diagnostic.cited.polarity_consistent
    assert diagnostic.cited.best_evidence_chunk_id == item.chunk_id
    assert diagnostic.cited.best_supporting_chunk_id is None
    assert not diagnostic.repair_eligible


@pytest.mark.parametrize(("text", "answer", "reason", "field"), [
    ("Allowance is 18 USD.", "Allowance is 19 USD.", "numeric_mismatch", "numeric_consistent"),
    ("Allowance is 18 USD.", "Allowance is 18 EUR.", "numeric_mismatch", "date_unit_consistent"),
    ("Effective date is 2025-01-02.", "Effective date is 2025-02-01.", "numeric_mismatch", "date_unit_consistent"),
    ("Employees receive reimbursement.", "Employees do not receive reimbursement.", "polarity_mismatch", "polarity_consistent"),
])
def test_diagnostics_separate_hard_check_failures(text, answer, reason, field):
    item = grounding_evidence(text)
    [diagnostic] = diagnose_claim_grounding(answer, [item.chunk_id], [item])
    assert diagnostic.support_reason == reason
    assert diagnostic.cited.lexical_pass
    assert getattr(diagnostic.cited, field) is False
    assert not diagnostic.citation_support


def test_claim_diagnostics_are_allowlisted_without_text_or_values():
    text = "SYNTHETIC-SECRET-CLAIM allowance is 41879.25 USD effective 2037-11-23."
    item = grounding_evidence(text)
    [diagnostic] = diagnose_claim_grounding(text, [item.chunk_id], [item])
    payload = asdict(diagnostic)
    output = json.dumps(payload)
    assert "SYNTHETIC-SECRET" not in output
    assert "41879.25" not in output
    assert "2037-11-23" not in output
    assert "USD" not in output
    assert set(payload) == {"claim_index", "support_reason", "citation_support", "support_exists_elsewhere", "repair_eligible", "cited", "authoritative"}
    allowed = {"lexical_score", "lexical_pass", "numeric_consistent", "date_unit_consistent", "value_consistent", "polarity_consistent", "best_evidence_chunk_id", "best_supporting_chunk_id", "best_candidate_count", "supported", "reason", "semantic_score", "semantic_pass", "support_path"}
    assert set(payload["cited"]) == set(payload["authoritative"]) == allowed


def test_empty_evidence_checks_are_not_applicable():
    [diagnostic] = diagnose_claim_grounding("Allowance is 18 USD.", [], [])
    assert diagnostic.cited.lexical_score is None
    assert diagnostic.cited.numeric_consistent is None
    assert diagnostic.cited.date_unit_consistent is None
    assert diagnostic.cited.polarity_consistent is None


def test_invalid_model_citation_is_not_echoed_by_claim_diagnostics():
    item = grounding_evidence("Allowance is 18 USD.")
    [diagnostic] = diagnose_claim_grounding(item.chunk.text, ["SYNTHETIC-SECRET-MODEL-CITATION"], [item])
    assert diagnostic.support_reason == "invalid_citation"
    assert not diagnostic.repair_eligible
    assert "SYNTHETIC-SECRET" not in json.dumps(asdict(diagnostic))


def test_repeated_case_filter_is_deterministic_and_rejects_missing_ids():
    cases = [BenchmarkCase(id=case_id, category="out_of_corpus", question="SYNTHETIC-SECRET-QUESTION", answerable=False, expected_status="refused") for case_id in ["SYN1", "SYN2", "SYN3"]]
    args = parse_args(["--benchmark", "synthetic.jsonl", "--chunks-file", "synthetic-chunks.jsonl", "--case-id", "SYN3", "--case-id", "SYN1", "--case-id", "SYN1"])
    assert [case.id for case in select_cases(cases, args.case_id)] == ["SYN1", "SYN3"]
    with pytest.raises(ValueError, match="Requested case IDs were not found"):
        select_cases(cases, ["missing"])


def test_filter_excludes_unselected_generation_and_refusal_has_no_claims():
    cases = [BenchmarkCase(id=case_id, category="out_of_corpus", question="SYNTHETIC-SECRET-QUESTION", answerable=False, expected_status="refused") for case_id in ["SYN1", "SYN2"]]
    item = grounding_evidence("Synthetic annual leave rule.")
    class Retriever:
        calls = 0
        def search(self, query, *, top_k=5):
            self.calls += 1
            return [item]
    class Generator:
        calls = 0
        def generate(self, prompt):
            self.calls += 1
            return json.dumps({"status": "refused", "answer": None, "citation_chunk_ids": [], "reason": "SYNTHETIC-SECRET-REASON"})
    retriever, generator = Retriever(), Generator()
    [record] = diagnose_cases(cases, [item.chunk], retriever, generation_mode="freeform", generator=generator, case_ids=["SYN2"])
    assert record["case_id"] == "SYN2"
    assert retriever.calls == generator.calls == 1
    assert record["actual_status"] == "refused"
    assert record["generations"][0]["claims"] == []
    assert record["generations"][0]["grounding_reason"] == "not_applicable"
    assert "SYNTHETIC-SECRET" not in json.dumps(record)


def test_initial_and_repair_claims_report_citation_support_separately():
    items = [grounding_evidence("Employees receive 24 annual leave days.", "synthetic-a"), grounding_evidence("Unused leave carryover is limited to 5 days.", "synthetic-b")]
    class Retriever:
        def search(self, query, *, top_k=5):
            return items
    class Generator:
        calls = 0
        def generate(self, prompt):
            self.calls += 1
            return json.dumps({"status": "answered", "answer": "Unused leave carryover is limited to 5 days.", "citation_chunk_ids": [items[0 if self.calls == 1 else 1].chunk_id]})
    case = BenchmarkCase(id="SYN4", category="factual", question="Carryover?", required_chunk_ids=[items[1].chunk_id])
    [record] = diagnose_cases([case], [item.chunk for item in items], Retriever(), generation_mode="freeform", generator=Generator())
    assert record["generation_calls"] == 2
    first, second = record["generations"]
    claim = first["claims"][0]
    assert claim["support_reason"] == "missing_citation_support"
    assert claim["support_exists_elsewhere"] and claim["repair_eligible"]
    assert claim["authoritative"]["best_supporting_chunk_id"] == items[1].chunk_id
    assert not claim["citation_support"]
    assert second["claims"][0]["citation_support"]
    assert second["grounding_reason"] == "supported"
    assert record["actual_status"] == "answered"
