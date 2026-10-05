"""Scripted synthetic comparison, not a measurement of Llama answer selection."""
from __future__ import annotations

import json
from dataclasses import dataclass

from app.evaluation.benchmark import BenchmarkCase, evaluate_pipeline
from app.generation.evidence import StatementEvidenceSelector
from app.generation.models import ModelGeneration
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


class FixedOrderScorer:
    """No inference: preserve the fixture's explicit evidence order."""

    def predict(self, pairs):
        return [float(-index) for index, _ in enumerate(pairs)]


class ScriptedGenerator:
    def __init__(self, output: str):
        self.output = output
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.output


def synthetic_evidence(*texts: str) -> list[RetrievalResult]:
    return [RetrievalResult(rank=i, score=1, chunk_id=f"synthetic-{i}", chunk=DocumentChunk(
        chunk_id=f"synthetic-{i}", text=text, source_filename=f"synthetic_{i}.pdf",
        source_path=f"synthetic_{i}.pdf", page_numbers=[i], section_path=["Synthetic Rules"],
    )) for i, text in enumerate(texts, 1)]


@dataclass(frozen=True)
class ScriptedCase:
    case: BenchmarkCase
    evidence: list[RetrievalResult]
    freeform: str
    extractive: str


def synthetic_generation_cases() -> list[ScriptedCase]:
    cases = []

    def add(name, category, question, texts, prose, ids, *, answerable=True, required=None):
        evidence = synthetic_evidence(*texts)
        citation_ids = [evidence[i - 1].chunk_id for i in ids]
        required = required or list(range(1, len(evidence) + 1))
        case = BenchmarkCase(id=name, category=category, question=question, answerable=answerable,
            expected_status="answered" if answerable else "refused",
            required_chunk_ids=[evidence[i - 1].chunk_id for i in required] if answerable else [])
        cases.append(ScriptedCase(case, evidence,
            ModelGeneration(status="answered" if prose else "refused", answer=prose,
                citation_chunk_ids=citation_ids if prose else []).model_dump_json(),
            json.dumps(dict(status="answered" if ids else "refused", evidence_ids=[f"E{i}" for i in ids]))))

    add("SYN-vacation", "paraphrase", "What annual vacation do staff receive?",
        ["Employees receive annual leave."], "Staff obtain annual vacation.", [1])
    add("SYN-remote", "paraphrase", "Can staff work from home with manager approval?",
        ["Staff can work remotely with manager approval."],
        "Employees may work from home after their supervisor approves.", [1])
    add("SYN-receipts", "paraphrase", "Where do expense receipts go?",
        ["Submit expense receipts to finance."], "Send proof of expenditure to the finance team.", [1])
    add("SYN-exact", "factual", "What is the annual leave allowance?",
        ["Employees receive 24 days of annual leave."], "Employees receive 24 days of annual leave.", [1])
    add("SYN-multi", "multi_chunk", "Who reviews expenses and who approves travel?",
        ["Finance reviews expense requests.", "Managers approve travel requests."],
        "Finance reviews expense requests.\nManagers approve travel requests.", [1, 2])
    add("SYN-table", "table", "What torque is required for bolt M8?",
        ["| Bolt | Torque |\n| --- | --- |\n| M8 | 18 Nm |"], "Table row: Bolt = M8; Torque = 18 Nm", [1])
    cases[-1].evidence[0].chunk.metadata["tables"] = [{
        "headers": ["Bolt", "Torque"], "rows": [["M8", "18 Nm"]],
        "row_records": [{"Bolt": "M8", "Torque": "18 Nm"}],
    }]
    add("SYN-unavailable", "out_of_corpus", "What dental insurance is provided?",
        ["Employees receive annual leave."], None, [], answerable=False)
    add("SYN-related-unavailable", "out_of_corpus", "Is unused leave paid out?",
        ["Employees receive annual leave."], None, [], answerable=False)
    # Keep failures visible: an ID contract cannot force a correct selection.
    add("SYN-model-refusal", "factual", "Who audits invoices?",
        ["Finance audits invoices."], None, [])
    add("SYN-incomplete", "multi_chunk", "Who reviews expenses and where are receipts sent?",
        ["Finance reviews expense requests.", "Submit expense receipts to finance."],
        "Finance reviews expense requests.", [1], required=[1, 2])
    return cases


def compare_scripted_generation() -> dict:
    cases = synthetic_generation_cases()
    by_question = {fixture.case.question: fixture for fixture in cases}

    class Retriever:
        def search(self, query, *, top_k=5):
            return by_question[query].evidence[:top_k]

    reports = {}
    for mode in ("freeform", "extractive"):
        class PerCaseService:
            def answer(self, question, evidence):
                fixture = by_question[question]
                service = GroundedGenerationService(
                    ScriptedGenerator(getattr(fixture, mode)), generation_mode=mode,
                    evidence_selector=StatementEvidenceSelector(FixedOrderScorer()),
                )
                return service.answer(question, evidence)

        reports[mode] = evaluate_pipeline(mode, Retriever(), PerCaseService(),
                                         [fixture.case for fixture in cases]).report["metrics"]
    return dict(experiment="scripted_synthetic_only", cases=len(cases), metrics=reports,
        limitations=["Scripted selections are not real-model accuracy.",
                     "Support does not prove question relevance or multi-part completeness.",
                     "Grounding and citation quality exclude refusals; denominators are reported."])
