"""Version-controlled synthetic evidence-selection benchmark; no private I/O."""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass

from app.generation.authority import DocumentAuthorityCatalog
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.repair import select_repair_evidence
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult
from app.retrieval.rerank import CrossEncoderReranker


@dataclass(frozen=True)
class SelectionCase:
    category: str
    question: str
    chunks: tuple[DocumentChunk, ...]
    required_unit_ids: frozenset[str]
    metadata_chunks: tuple[DocumentChunk, ...] = ()


def _chunk(name, text, *, tables=None, filename=None):
    filename = filename or name + ".pdf"
    return DocumentChunk(chunk_id=name, text=text, source_filename=filename, source_path=filename,
                         page_numbers=[2], section_path=["Synthetic handbook"],
                         metadata={"tables": tables} if tables else {})


def synthetic_selection_cases() -> tuple[SelectionCase, ...]:
    """Questions and gold statement IDs are authored before model measurement."""
    unrelated = _chunk("syn-unrelated", "Printers use recycled paper. The cafeteria closes at sunset. Desks are cleaned weekly.")
    def case(category, question, chunks, gold):
        return SelectionCase(category, question, tuple([*chunks, unrelated]), frozenset(gold))
    current = _chunk("syn-current", "Employees receive 24 days of annual leave.", filename="SYN-101_Leave_Policy.pdf")
    old = _chunk("syn-old", "Employees receive 18 days of annual leave.", filename="SYN-202_Leave_Policy_superseded.pdf")
    metadata = tuple(_chunk(name + "-meta", f"Document: Synthetic Leave Policy\nVersion: {version}\nEffective: {effective}", filename=filename)
                     for name, version, effective, filename in [
                         ("syn-current", 2, "2025-01-01", current.source_filename),
                         ("syn-old", 1, "2024-01-01", old.source_filename)])
    return (
        case("factual", "How many days of annual leave do employees receive?", [
            _chunk("syn-leave", "Leave requests use the staff portal. Employees receive 24 days of annual leave. Training attendance is recorded monthly."),
            _chunk("syn-training", "Employees receive 3 days of induction training.")], {"syn-leave:s2"}),
        case("paraphrase", "Where should staff send proof of expenditure?", [
            _chunk("syn-receipts", "Send purchase receipts to finance. Submit badge applications to security."),
            _chunk("syn-budget", "Finance publishes the departmental expenditure budget quarterly.")], {"syn-receipts:s1"}),
        case("lexical_distractor", "What is the deadline for submitting travel expense claims?", [
            _chunk("syn-travel", "Travel expense claims are audited quarterly. Submit travel expense claims within 7 days after returning."),
            _chunk("syn-review", "The travel expense claims review calendar is updated every month.")], {"syn-travel:s2"}),
        case("wrong_rule", "Can unused annual leave be carried into the next year?", [
            _chunk("syn-carry", "Up to 5 days of unused annual leave may be carried into the next year."),
            _chunk("syn-payout", "Unused annual leave is paid out only when employment ends.")], {"syn-carry:s1"}),
        case("multi_chunk", "Who approves expense claims and when must employees submit them?", [
            _chunk("syn-approver", "The finance manager approves expense claims."),
            _chunk("syn-deadline", "Employees must submit expense claims within 7 days after returning."),
            _chunk("syn-draft", "Employees may save draft expense claims in the portal.")], {"syn-approver:s1", "syn-deadline:s1"}),
        case("table", "What tightening torque is specified for the M8 bolt?", [
            _chunk("syn-torque", "Use a calibrated torque wrench.", tables=[{
                "headers": ["Bolt", "Torque"], "rows": [["M6", "10 Nm"], ["M8", "18 Nm"], ["M10", "36 Nm"]],
                "row_records": [{"Bolt": "M6", "Torque": "10 Nm"}, {"Bolt": "M8", "Torque": "18 Nm"}, {"Bolt": "M10", "Torque": "36 Nm"}],
            }]), _chunk("syn-bolts", "The M8 bolt is stored in cabinet 4.")], {"syn-torque:t1:r2"}),
        SelectionCase("versioned", "What is the current annual leave allowance?", (old, current, unrelated),
                      frozenset({"syn-current:s1"}), metadata),
        case("unrelated_distractors", "Where do visitors collect an access badge?", [
            _chunk("syn-visitors", "Visitors collect an access badge at reception. Return badges when leaving."),
            _chunk("syn-parking", "Visitors park in the east lot. Office lights switch off at night.")], {"syn-visitors:s1"}),
        case("actor_sensitive", "Who authorizes business travel?", [
            _chunk("syn-manager", "Managers authorize business travel."),
            _chunk("syn-finance", "Finance records business travel expenses. Employees request business travel approval.")], {"syn-manager:s1"}),
        case("condition_exception", "When are meal expenses reimbursable and what is excluded?", [
            _chunk("syn-meals", "Meal expenses are reimbursable only during approved business travel. Alcohol is excluded from meal reimbursement."),
            _chunk("syn-menu", "The cafeteria publishes meal menus daily.")], {"syn-meals:s1", "syn-meals:s2"}),
        case("list", "What must a visitor bring to register at reception?", [
            _chunk("syn-registration", "Visitor registration requires:\n- A photo ID.\n- An invitation from the host."),
            _chunk("syn-contact", "Hosts receive reception notifications by email.")], {"syn-registration:s1", "syn-registration:s2"}),
    )


def evaluate_evidence_selection(model, cases=None):
    """Same reranked candidate pool for both arms; no LLM or retrieval tuning."""
    cases = cases or synthetic_selection_cases()
    reranker = CrossEncoderReranker(model)
    selector = StatementEvidenceSelector(reranker.scoring_model)
    # A synthetic warmup is excluded from all measured selector latency.
    selector.select("Where are badges collected?", [RetrievalResult(rank=1, score=1, chunk_id="warmup",
        chunk=_chunk("warmup", "Badges are collected at reception."))])
    records = []
    for case in cases:
        items = [RetrievalResult(rank=i, score=1, chunk_id=chunk.chunk_id, chunk=chunk) for i, chunk in enumerate(case.chunks, 1)]
        ranked = reranker.rerank(case.question, items, top_k=12)
        catalog = DocumentAuthorityCatalog([*case.chunks, *case.metadata_chunks])
        authority = catalog.resolve(case.question, ranked)
        allowed = select_repair_evidence(case.question, authority.evidence, catalog) if authority.status != "conflict" else []
        baseline = extract_evidence_units(allowed[:5])
        pack = selector.select(case.question, allowed)
        arms = {}
        for name, units in (("chunk_only", baseline), ("statement_selection", pack.units)):
            ids = [unit.unit_id for unit in units]
            required = case.required_unit_ids
            arms[name] = {
                **{f"recall@{k}": len(set(ids[:k]) & required) / len(required) for k in (1, 3, 5)},
                **{f"full_evidence@{k}": float(required <= set(ids[:k])) for k in (5, 8)},
                "context_full_evidence": float(required <= set(ids)),
                "context_statements": len(units), "context_characters": sum(len(unit.text) for unit in units),
            }
        records.append(dict(category=case.category, multi_evidence=len(case.required_unit_ids) > 1,
                            arms=arms, selector_seconds=pack.selection_seconds))
    summary = {}
    for arm in ("chunk_only", "statement_selection"):
        summary[arm] = {key: statistics.mean(record["arms"][arm][key] for record in records)
                        for key in records[0]["arms"][arm]}
        for k in (5, 8):
            summary[arm][f"multi_full_evidence@{k}"] = statistics.mean(
                record["arms"][arm][f"full_evidence@{k}"] for record in records if record["multi_evidence"])
    latencies = sorted(record["selector_seconds"] for record in records)
    return dict(cases=len(cases), metrics=summary, categories=records,
                selector_mean_seconds=statistics.mean(latencies),
                selector_p95_seconds=latencies[math.ceil(.95 * len(latencies)) - 1],
                model_reused=selector.scoring_model is reranker.scoring_model)
