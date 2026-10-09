"""Synthetic coverage, extractive completeness and version-scope safety."""
import json
from dataclasses import replace

import pytest

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.answerability import CONTENT_FREE_RESPONSES
from app.generation.comparison import comparison_answer_is_supported, construct_comparison_answer, resolve_version_comparison
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.grounding import GenerationValidationError, assess_grounding
from app.generation.intent import detect_query_intent
from app.generation.prompting import build_extractive_prompt
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


def item(identifier, text, section="Rules", filename="SYN_Programme.pdf", metadata=None):
    chunk = DocumentChunk(chunk_id=identifier, text=text, source_filename=filename,
                          source_path=filename, section_path=["Programme", section],
                          page_numbers=[2], metadata=metadata or {})
    return RetrievalResult(rank=1, score=1, chunk_id=identifier, chunk=chunk)


class Scorer:
    def __init__(self, scores=None):
        self.scores = scores or {}
        self.calls = []

    def predict(self, pairs):
        self.calls.append(list(pairs))
        return [0 if text in CONTENT_FREE_RESPONSES else
                next((score for phrase, score in self.scores.items() if phrase in text), 10)
                for _, text in pairs]


class Generator:
    def __init__(self, ids=None, refused=False):
        self.ids, self.refused, self.prompts = ids, refused, []

    def generate(self, prompt):
        self.prompts.append(prompt)
        evidence = json.loads(prompt.split("EVIDENCE_JSON\n", 1)[1])
        ids = self.ids if self.ids is not None else [row["evidence_id"] for row in evidence]
        return json.dumps(dict(status="refused" if self.refused else "answered",
                               evidence_ids=[] if self.refused else ids))


@pytest.mark.parametrize("question,field", [
    ("Give an overview of the programme.", "broad"),
    ("List all programme requirements.", "broad"),
    ("Compare current and previous versions.", "comparison"),
    ("Compare rules in 2023 and 2025.", "comparison"),
    ("What applied as of 2023-01-01?", "historical"),
    ("How is product AX classified?", "table"),
])
def test_intent_features_are_deterministic(question, field):
    intent = detect_query_intent(question)
    assert getattr(intent, field)
    assert intent == detect_query_intent(question.upper())


def test_eligibility_conditions_timing_and_payment_facets():
    intent = detect_query_intent("Who is eligible, under which conditions and when is payment due?")
    assert {"eligibility", "conditions", "timing", "payment"} <= intent.facets


def test_ordinary_comparison_and_single_historical_scope_are_not_version_comparisons():
    assert not detect_query_intent("Compare travel and parking requirements.").comparison
    assert not detect_query_intent("What were the rules in 2023?").comparison
    assert not detect_query_intent("What superseded policy is currently applicable?").comparison


def test_approval_actor_question_does_not_trigger_eligibility_focus():
    assert "eligibility" not in detect_query_intent("Who approves expense requests?").facets
    assert "eligibility" in detect_query_intent("Who can apply for the programme?").facets


def test_broad_pack_covers_sibling_sections_avoids_duplicates_and_unrelated_documents():
    items = [item("headline", "Programme awards are reviewed quarterly. Programme awards are approved centrally.", "Awards"),
             item("duplicate", "Programme awards are reviewed quarterly.", "Awards"),
             item("eligibility", "Programme applicants require active employment.", "Eligibility"),
             item("timing", "Programme payments follow probation completion.", "Payment timing"),
             item("exceptions", "Programme exceptions require written approval.", "Exceptions"),
             item("procedure", "Programme nominations use the internal form.", "Procedure"),
             item("noise", "Printers use recycled paper.", "Printers", "SYN_Printer.pdf")]
    scorer = Scorer({"reviewed": 10.2, "Printers": 10.05})
    pack = StatementEvidenceSelector(scorer).select("Give an overview of the programme.", items)
    assert len(pack.units) == 6
    assert {unit.chunk.section_path[-1] for unit in pack.units} == {
        "Awards", "Eligibility", "Payment timing", "Exceptions", "Procedure"}
    assert all(unit.chunk.source_filename == "SYN_Programme.pdf" for unit in pack.units)
    assert len({unit.text for unit in pack.units}) == 6
    assert pack.deduplicated_statement_count == 1
    assert len(scorer.calls) == 1 and len(scorer.calls[0]) == 8
    assert items[1].chunk.text == "Programme awards are reviewed quarterly."


def test_focus_facets_win_near_ties_but_not_overwhelming_score_gaps():
    items = [item("benefit", "Employees receive programme awards.", "Benefits"),
             item("noise", "The website displays a programme logo.", "Branding"),
             item("eligible", "Only permanent employees are eligible.", "Eligibility"),
             item("paid", "Payment is due after probation.", "Timing")]
    scorer = Scorer({"receive": 10.1, "website": 10.05, "permanent": 10, "probation": 9.95})
    pack = StatementEvidenceSelector(scorer, max_statements=2).select("Who is eligible and when is payment due?", items)
    assert {unit.chunk.chunk_id for unit in pack.units} == {"eligible", "paid"}
    dominant = StatementEvidenceSelector(Scorer({"receive": 20}), max_statements=1).select("Who is eligible?", items)
    assert dominant.units[0].chunk.chunk_id == "benefit"


def test_broad_multi_document_explicit_categories_survive_primary_document_preference():
    items = [item("leave", "Employees receive annual leave.", "Leave", "SYN_Leave.pdf"),
             item("leave-more", "Employees request leave online.", "Requests", "SYN_Leave.pdf"),
             item("travel", "Employees submit travel receipts.", "Travel", "SYN_Travel.pdf")]
    pack = StatementEvidenceSelector(Scorer({"annual leave": 10.2}), max_statements=2).select("List leave and travel rules.", items)
    assert {unit.chunk.chunk_id for unit in pack.units} == {"leave", "travel"}


def test_repeated_rules_do_not_hide_different_conditions_or_values():
    items = [item("a", "Awards require approval. Awards require approval."),
             item("b", "Awards require approval after probation."),
             item("c", "Awards are 40 USD."), item("d", "Awards are 50 USD.")]
    pack = StatementEvidenceSelector(Scorer()).select("List the award rules.", items)
    assert len(pack.units) == 4
    assert {"Awards are 40 USD.", "Awards are 50 USD."} <= {unit.text for unit in pack.units}


def test_classification_view_ignores_unrelated_columns_but_keeps_identity_and_conditions():
    tables = [{"self_ref": "#/tables/0", "headers": ["Product", "Category", "Condition", "Weight", "Colour"],
               "row_records": [{"Product": "AX", "Category": "Class B", "Condition": "Dry locations only",
                                "Weight": "12 kg", "Colour": "Green"}]}]
    items = [item("table", "| AX | Class B | Dry locations only | 12 kg | Green |", "Classification", metadata={"tables": tables})]
    generator = Generator()
    service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("How is product AX classified?", items)
    assert answer.status == "answered"
    assert answer.answer == "Table row: Product = AX; Category = Class B; Condition = Dry locations only"
    assert "12 kg" not in generator.prompts[0] and "Green" not in generator.prompts[0]
    assert items[0].chunk.metadata["tables"] == tables
    assert answer.citations[0].page_numbers == [2]
    weight_pack = StatementEvidenceSelector(Scorer()).select("What category and weight apply to product AX?", items)
    assert "Weight = 12 kg" in weight_pack.units[0].text


def versions(*, inconsistent=False, negative_old=False):
    old_file, current_file = "SYN-101_Leave_Policy_superseded.pdf", "SYN-202_Leave_Policy.pdf"
    old = item("old-rule", "Employees do not receive annual leave." if negative_old else "Employees receive 18 annual leave days.", "Entitlement", old_file)
    current = item("current-rule", "Employees receive annual leave." if negative_old else "Employees receive 24 annual leave days.", "Entitlement", current_file)
    metadata = [item("old-meta", "Document: Leave Policy\nVersion: 3\nEffective: 2023-01-01\nOwner: HR" if inconsistent else
                     "Document: Leave Policy\nVersion: 1\nEffective: 2023-01-01\nOwner: HR", filename=old_file),
                item("current-meta", "Document: Leave Policy\nVersion: 2\nEffective: 2025-01-01\nOwner: HR", filename=current_file)]
    return [current, old], [current.chunk, old.chunk, *(item.chunk for item in metadata)]


def comparison_service(items, chunks, generator=None):
    generator = generator or Generator()
    scorer = Scorer()
    service = GroundedGenerationService(generator, authority_chunks=chunks, evidence_selector=StatementEvidenceSelector(scorer))
    return service, generator, scorer


def test_current_vs_old_comparison_preserves_both_scopes_citations_and_source_rules():
    items, chunks = versions()
    service, generator, scorer = comparison_service(items, chunks)
    answer = service.answer("Compare the current and previous versions of the leave policy.", items)
    assert answer.status == "answered" and answer.reason == "version_comparison"
    assert "Current version (version 2) [effective 2025-01-01]" in answer.answer
    assert "Historical comparison only (version 1) [effective 2023-01-01]" in answer.answer
    assert answer.answer.startswith("Current version")
    assert "24 annual leave days" in answer.answer and "18 annual leave days" in answer.answer
    assert {citation.chunk_id for citation in answer.citations} == {"current-rule", "old-rule"}
    assert all(citation.page_numbers == [2] for citation in answer.citations)
    assert '"authority_role": "comparison_only"' in generator.prompts[0]
    assert "Owner:" not in generator.prompts[0] and "old-meta" not in generator.prompts[0]
    assert len(generator.prompts) == 1 and len(scorer.calls) == 2
    assert service.min_token_overlap == .65 and service.semantic_scorer is None
    assert all("comparison_scope" not in item.chunk.metadata for item in items)
    assert comparison_answer_is_supported("Compare current and previous leave policy versions.", answer, items, service.authority_catalog)


def test_expected_version_polarity_difference_is_checked_per_scope_not_mixed():
    items, chunks = versions(negative_old=True)
    service, generator, scorer = comparison_service(items, chunks)
    answer = service.answer("Compare current and previous leave policy versions.", items)
    assert answer.status == "answered"
    assert "Employees receive annual leave." in answer.answer
    assert "Employees do not receive annual leave." in answer.answer
    assert comparison_answer_is_supported("Compare current and previous leave policy versions.", answer, items, service.authority_catalog)


@pytest.mark.parametrize("mutation", ["value", "scope", "citation", "extra_fact"])
def test_comparison_audit_rejects_tampered_claims_labels_and_citations(mutation):
    items, chunks = versions()
    service, generator, scorer = comparison_service(items, chunks)
    question = "Compare current and previous leave policy versions."
    answer = service.answer(question, items)
    if mutation == "value":
        answer = answer.model_copy(update={"answer": answer.answer.replace("18 annual", "19 annual")})
    elif mutation == "scope":
        answer = answer.model_copy(update={"answer": answer.answer.replace("version 1", "version 9")})
    elif mutation == "citation":
        answer = answer.model_copy(update={"citations": answer.citations[:1]})
    else:
        answer = answer.model_copy(update={"answer": answer.answer + "\nInsurance is free."})
    assert not comparison_answer_is_supported(question, answer, items, service.authority_catalog)


def test_synthetic_pipeline_reports_scoped_comparison_grounding_and_valid_citations():
    from app.evaluation.benchmark import BenchmarkCase, evaluate_pipeline

    items, chunks = versions(negative_old=True)
    service, generator, scorer = comparison_service(items, chunks)
    case = BenchmarkCase(id="synthetic-comparison", category="versioned",
                         question="Compare current and previous leave policy versions.",
                         required_chunk_ids=["current-rule", "old-rule"])
    class Retriever:
        def search(self, question, *, top_k):
            return items
    report = evaluate_pipeline("synthetic", Retriever(), service, [case]).report
    assert report["metrics"]["status_accuracy"] == 1
    assert report["metrics"]["groundedness"] == 1
    assert report["metrics"]["citation_validity"] == 1
    assert report["metrics"]["citation_completeness"] == 1


@pytest.mark.parametrize("question", [
    "Compare current leave policy with version 1.0.",
    "Compare leave policy versions 1 and 2.",
    "How does the current leave policy differ from the prior version?",
    "Compare the leave policy in 2023 and 2025.",
    "Compare leave policy as of 2023-01-01 and 2025-01-01.",
])
def test_supported_explicit_comparison_scopes(question):
    items, chunks = versions()
    service, generator, scorer = comparison_service(items, chunks)
    answer = service.answer(question, items)
    assert answer.status == "answered"
    assert {citation.chunk_id for citation in answer.citations} == {"old-rule", "current-rule"}


def test_explicit_metadata_beats_misleading_filename_in_comparison_and_normal_mode():
    items, chunks = versions()
    originals = {"SYN-101_Leave_Policy_superseded.pdf": "SYN-101_Leave_Policy.pdf",
                 "SYN-202_Leave_Policy.pdf": "SYN-202_Leave_Policy_superseded.pdf"}
    swapped = [chunk.model_copy(update={"source_filename": originals[chunk.source_filename],
                                       "source_path": originals[chunk.source_filename]}) for chunk in chunks]
    by_id = {chunk.chunk_id: chunk for chunk in swapped}
    evidence = [item.model_copy(update={"chunk": by_id[item.chunk_id]}) for item in items]
    for question, expected in (("Compare current and previous leave policy versions.", {"old-rule", "current-rule"}),
                               ("Current leave policy?", {"current-rule"})):
        service, generator, scorer = comparison_service(evidence, swapped)
        answer = service.answer(question, evidence)
        assert answer.status == "answered"
        assert {citation.chunk_id for citation in answer.citations} == expected


def test_comparison_does_not_hide_conflicts_within_current_version():
    items, chunks = versions()
    contradictory = item("current-other", "Employees receive 30 annual leave days.", filename=items[0].chunk.source_filename)
    service, generator, scorer = comparison_service([*items, contradictory], [*chunks, contradictory.chunk])
    answer = service.answer("Compare current and previous leave policy versions.", [*items, contradictory])
    assert answer.status == "conflict" and generator.prompts == scorer.calls == []


def test_previous_version_is_not_guessed_from_retrieved_subset():
    items, chunks = versions()
    intermediate = item("middle-meta", "Document: Leave Policy\nVersion: 1.5\nEffective: 2024-01-01\nOwner: HR",
                        filename="SYN-151_Leave_Policy_v1.5.pdf")
    service, generator, scorer = comparison_service(items, [*chunks, intermediate.chunk])
    answer = service.answer("Compare current and previous leave policy versions.", items)
    assert answer.reason == "insufficient_comparison_evidence"
    assert generator.prompts == []


def test_all_versions_requires_known_unretrieved_historical_content():
    items, chunks = versions()
    intermediate = item("middle-meta", "Document: Leave Policy\nVersion: 1.5\nEffective: 2024-01-01\nOwner: HR",
                        filename="SYN-151_Leave_Policy_v1.5.pdf")
    service, generator, scorer = comparison_service(items, [*chunks, intermediate.chunk])
    assert service.answer("Compare all leave policy versions.", items).reason == "insufficient_comparison_evidence"
    assert generator.prompts == []


def test_classification_focus_retains_unknown_and_qualifying_columns():
    tables = [{"headers": ["Product", "Category", "Scope", "Weight", "Colour"],
               "row_records": [{"Product": "AX", "Category": "Class B", "Scope": "Indoor use",
                                "Weight": "Only below 12 kg", "Colour": "Green"}]}]
    pack = StatementEvidenceSelector(Scorer()).select("Classify product AX.", [item("table", "", metadata={"tables": tables})])
    assert "Scope = Indoor use" in pack.units[0].text
    assert "Weight = Only below 12 kg" in pack.units[0].text
    assert "Green" not in pack.units[0].text


def test_classification_sparse_records_preserve_unlisted_context_without_crashing():
    tables = [{"headers": ["Product", "Category", "Colour"],
               "row_records": [{"Product": "AX", "Category": "Class B", "Scope": "Dry locations only"}]}]
    pack = StatementEvidenceSelector(Scorer()).select("Classify product AX.", [item("table", "", metadata={"tables": tables})])
    assert pack.units[0].text == "Table row: Product = AX; Category = Class B; Scope = Dry locations only"


def test_unrelated_version_families_do_not_make_selected_comparison_incomplete():
    items, chunks = versions()
    printer_current = item("printer-current", "Printers use recycled paper.", filename="SYN-302_Printer_Policy.pdf")
    printer_old = item("printer-old", "Printers use plain paper.", filename="SYN-301_Printer_Policy_superseded.pdf")
    printer_metadata = [item("printer-current-meta", "Document: Printer Policy\nVersion: 2\nEffective: 2025-01-01\nOwner: IT", filename=printer_current.chunk.source_filename),
                        item("printer-old-meta", "Document: Printer Policy\nVersion: 1\nEffective: 2023-01-01\nOwner: IT", filename=printer_old.chunk.source_filename)]
    generator = Generator(ids=["E1", "E2"])
    scorer = Scorer({"Printers": 0})
    service = GroundedGenerationService(generator, authority_chunks=[*chunks, printer_current.chunk, printer_old.chunk,
                                        *(entry.chunk for entry in printer_metadata)],
                                        evidence_selector=StatementEvidenceSelector(scorer))
    answer = service.answer("Compare current and previous leave policy versions.", [*items, printer_current, printer_old])
    assert answer.status == "answered"
    assert {c.chunk_id for c in answer.citations} == {"current-rule", "old-rule"}
    assert "Printers" not in answer.answer


def test_normal_and_single_historical_authority_are_unchanged():
    items, chunks = versions()
    for question, expected in (("Current leave policy?", "current-rule"), ("What leave policy applied in 2023?", "old-rule")):
        service, generator, scorer = comparison_service(items, chunks)
        answer = service.answer(question, items)
        assert answer.status == "answered" and [c.chunk_id for c in answer.citations] == [expected]
        other = "18 annual leave days" if expected == "current-rule" else "24 annual leave days"
        assert other not in generator.prompts[0]


def test_unresolved_authority_blocks_comparison_before_selection_or_model_call():
    items, chunks = versions(inconsistent=True)
    service, generator, scorer = comparison_service(items, chunks)
    answer = service.answer("Compare current and previous leave policy versions.", items)
    assert answer.status == "conflict" and generator.prompts == scorer.calls == []


@pytest.mark.parametrize("question", [
    "Compare version 1 and version 9 of the leave policy.",
    "Compare leave policy versions in 2022 and 2025.",
])
def test_unknown_version_or_inapplicable_historical_date_fails_closed(question):
    items, chunks = versions()
    service, generator, scorer = comparison_service(items, chunks)
    assert service.answer(question, items).status != "answered"
    assert generator.prompts == []


def test_missing_old_content_refuses_but_curated_counterpart_completes_selection():
    items, chunks = versions()
    question = "Compare current and previous leave policy versions."
    service, generator, scorer = comparison_service(items, chunks)
    assert service.answer(question, items[:1]).reason == "insufficient_comparison_evidence"
    assert generator.prompts == []
    service, generator, scorer = comparison_service(items, chunks, Generator(ids=["E1"]))
    answer = service.answer(question, items)
    assert answer.status == "answered"
    assert {c.chunk_id for c in answer.citations} == {"old-rule", "current-rule"}
    assert len(generator.prompts) == 1


def test_comparison_packing_reserves_lower_ranked_proven_prior_scope():
    items, chunks = versions()
    decision = resolve_version_comparison("Compare current and previous versions.", items, DocumentAuthorityCatalog(chunks))
    current, old = decision.evidence
    current = current.model_copy(update={"chunk": current.chunk.model_copy(update={"text": "\n".join(f"Current distinct rule {i}." for i in range(6))})})
    pack = StatementEvidenceSelector(Scorer({"Current distinct": 20})).select("Compare current and previous versions.", [current, old])
    assert len(pack.units) == 6
    assert {unit.chunk.metadata["authority_role"] for unit in pack.units} == {"current", "comparison_only"}


@pytest.mark.parametrize("replacement", [
    "Employees receive 19 annual leave days.",
    "Employees do not receive 18 annual leave days.",
    "Employees receive 18 annual leave hours.",
])
def test_comparison_does_not_weaken_claim_value_or_polarity_checks(replacement):
    items, chunks = versions()
    decision = resolve_version_comparison("Compare current and previous versions.", items, DocumentAuthorityCatalog(chunks))
    units = extract_evidence_units(decision.evidence)
    units = [replace(unit, text=replacement) if unit.chunk.chunk_id == "old-rule" else unit for unit in units]
    scopes = {item.chunk.metadata["comparison_scope"] for item in decision.evidence}
    with pytest.raises(GenerationValidationError):
        construct_comparison_answer(units, decision.evidence, min_token_overlap=.65, required_scopes=scopes)


def test_prompt_complete_selection_contract_keeps_strict_ids_and_refusal():
    units = extract_evidence_units([item("unit", "Employees receive leave.")])
    prompt = build_extractive_prompt("Give an overview of the policy.", units)
    for phrase in ("ALL distinct evidence IDs", "do not stop after the first sufficient fact",
                   "all clearly relevant categories", "BOTH version scopes", "ignore unrelated attributes",
                   "refuse", "Do not write an answer", "Do not infer new facts"):
        assert phrase in prompt
    assert json.loads(prompt.split("EVIDENCE_JSON\n", 1)[1])[0]["text"] == units[0].text
    assert "keep explicit comparison scopes separate" in prompt
    assert "or combine different policy versions" not in prompt


def test_insufficient_evidence_model_refusal_and_invalid_citation_fail_closed():
    items = [item("leave", "Employees receive annual leave.")]
    for generator in (Generator(refused=True), Generator(ids=["E8"])):
        service = GroundedGenerationService(generator, evidence_selector=StatementEvidenceSelector(Scorer()))
        answer = service.answer("Is dental insurance available?", items)
        assert answer.status == "refused" and not answer.citations
        assert len(generator.prompts) == 1
    service = GroundedGenerationService(Generator(), evidence_selector=StatementEvidenceSelector(Scorer()))
    assert service.answer("Policy?", []).status == "refused"


def test_broad_atomic_answer_retains_all_claims_and_original_citation_provenance():
    items = [item("a", "Employees request leave online.", "Requests"),
             item("b", "Employees submit travel receipts.", "Receipts")]
    service = GroundedGenerationService(Generator(), evidence_selector=StatementEvidenceSelector(Scorer()))
    answer = service.answer("List leave and travel rules.", items)
    assert answer.status == "answered" and len(answer.answer.splitlines()) == 2
    assert {c.chunk_id for c in answer.citations} == {"a", "b"}
    assert all(c.source_filename == "SYN_Programme.pdf" and c.page_numbers == [2] for c in answer.citations)
    assert assess_grounding(answer.answer, [c.chunk_id for c in answer.citations], items).supported
