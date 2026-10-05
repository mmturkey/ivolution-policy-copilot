"""General synthetic question relevance labels, independent of private benchmarks."""
from __future__ import annotations

from dataclasses import dataclass

from app.evaluation.extractive_generation import synthetic_evidence
from app.generation.evidence import StatementEvidenceSelector
from app.generation.relevance import selection_is_relevant
from app.generation.repair import _entity_tokens, _meaning_anchors
from app.evaluation.relevance_baseline import lead_rank_guard


@dataclass(frozen=True)
class RelevanceCase:
    case_id: str
    category: str
    question: str
    statements: tuple[str, ...]
    selected: tuple[int, ...]
    relevant: bool
    table: bool = False


def legacy_anchor_guard(question, units):
    """Frozen pre-change baseline; not called by production generation."""
    question_words = {"how", "many", "much", "long", "which", "who", "why", "please", "tell", "about",
                      "could", "would", "explain", "describe", "available", "apply", "applies", "provided"}
    anchors = _meaning_anchors(question) - question_words
    return bool(units and anchors) and all(anchors & _meaning_anchors(unit.text) for unit in units) and (
        _entity_tokens(question) <= set().union(*(_entity_tokens(unit.text) for unit in units)))


def synthetic_relevance_cases():
    data = [
        ("direct", "What annual leave allowance do employees receive?",
         ("Employees receive 24 days of annual leave.", "Parking permits expire annually."), (1,), True),
        ("paraphrase", "Where should staff send proof of expenditure?",
         ("Submit expense receipts to finance.", "Finance reviews quarterly forecasts."), (1,), True),
        ("synonyms", "How is a lost access badge replaced?",
         ("Report missing security passes to Facilities for a replacement.", "The cafeteria serves lunch at noon."), (1,), True),
        ("synonyms", "May personnel perform their duties from home with supervisory consent?",
         ("Staff can work remotely with manager approval.", "Staff park in the north garage."), (1,), True),
        ("paraphrase", "How much unused holiday can be moved into the following year?",
         ("Employees may carry over five unused leave days into the next calendar year.", "Employees receive 24 days of annual leave."), (1,), True),
        ("condition", "Can employees work remotely without manager approval?",
         ("Employees cannot work remotely without manager approval.", "Employees park in the north garage."), (1,), True),
        ("exception", "When is a receipt unnecessary for meal reimbursement?",
         ("Meal reimbursement requires a receipt except when the supplier cannot issue one.", "Meal reimbursement is capped at 40 USD."), (1,), True),
        ("multi_part", "Who reviews expense requests and who approves travel requests?",
         ("Finance reviews expense requests.", "Managers approve travel requests.", "Printers use recycled paper."), (1, 2), True),
        ("multi_part", "Where are expense receipts sent and how are missing security passes replaced?",
         ("Submit expense receipts to finance.", "Report missing security passes to Facilities for a replacement."), (1, 2), True),
        ("actor", "Can contractors work remotely?",
         ("Contractors may work remotely with manager approval.", "Employees may work remotely with manager approval."), (1,), True),
        ("condition", "What reimbursement applies to personal travel?",
         ("Personal travel is not reimbursed.", "Approved business travel is reimbursed."), (1,), True),
        ("opposite", "Which workshop activities are forbidden for trainees?",
         ("Trainees are forbidden from operating cranes.", "Trainees are permitted to use hand tools."), (1,), True),
        ("wrong_rule", "How much unused leave can employees carry into next year?",
         ("Employees may carry over five unused leave days into the next calendar year.", "Employees receive 24 days of annual leave."), (2,), False),
        ("wrong_rule", "Who approves travel requests?",
         ("Managers approve travel requests.", "Finance reviews expense requests."), (2,), False),
        ("actor", "Can contractors work remotely?",
         ("Contractors may work remotely with manager approval.", "Employees may work remotely with manager approval."), (2,), False),
        ("actor", "What training is required for visitors?",
         ("Employees must complete annual safety training.",), (1,), False),
        ("wrong_condition", "Can employees work remotely without manager approval?",
         ("Employees cannot work remotely without manager approval.", "Employees can work remotely with manager approval."), (2,), False),
        ("wrong_condition", "What reimbursement applies to personal travel?",
         ("Approved business travel is reimbursed.",), (1,), False),
        ("opposite", "Which workshop activities are forbidden for trainees?",
         ("Trainees are permitted to operate cranes.",), (1,), False),
        ("unrelated", "What dental insurance is available?",
         ("Employees receive 24 days of annual leave.",), (1,), False),
        ("unrelated", "How is a lost access badge replaced?",
         ("The cafeteria serves lunch at noon.", "Parking permits expire annually."), (1,), False),
        ("related_document", "Where should staff send proof of expenditure?",
         ("Submit expense receipts to finance.", "Finance reviews quarterly forecasts."), (2,), False),
        ("shared_vocabulary", "What is the deadline for submitting expense receipts?",
         ("Submit expense receipts within five working days.", "Expense receipt templates are stored on the intranet."), (2,), False),
        ("multi_part_distractor", "Who reviews expense requests and who approves travel requests?",
         ("Finance reviews expense requests.", "Managers approve travel requests.", "Travel request templates are blue."), (1, 3), False),
    ]
    cases = [RelevanceCase(f"SYN-REL-{i:02d}", category, question, texts, selected, relevant)
             for i, (category, question, texts, selected, relevant) in enumerate(data, 1)]
    for category, question, relevant in (
        ("table", "What torque does bolt M8 require?", True),
        ("table_identifier", "What torque does bolt M10 require?", False),
    ):
        cases.append(RelevanceCase(f"SYN-REL-{len(cases)+1:02d}", category, question,
            ("| Bolt | Torque |\n| --- | --- |\n| M8 | 18 Nm |",), (1,), relevant, table=True))
    # Preserve all previous labels; add complementary and lower-ranked valid evidence.
    cases.extend([
        RelevanceCase("SYN-REL-27", "complementary", "How do employees submit expense claims?",
            ("Employees submit expense claims through the expense portal.",
             "Attach receipts to each expense claim."), (1, 2), True),
        RelevanceCase("SYN-REL-28", "second_valid", "What annual leave do employees receive?",
            ("Employees receive 24 days of annual leave.", "Employees receive 24 days of annual leave each year."), (1, 2), True),
        RelevanceCase("SYN-REL-29", "complementary_identifier", "How is bolt M8 installed?",
            ("Bolt M8 is tightened to 18 Nm.", "Use a calibrated torque wrench for installation."), (1, 2), True),
    ])
    return tuple(cases)


def case_evidence(case):
    items = synthetic_evidence(*case.statements)
    if case.table:
        items[0].chunk.metadata["tables"] = [{"headers": ["Bolt", "Torque"], "rows": [["M8", "18 Nm"]]}]
    return items


def relevance_metrics(labels, predictions):
    tp = sum(label and pred for label, pred in zip(labels, predictions, strict=True))
    fp = sum(not label and pred for label, pred in zip(labels, predictions, strict=True))
    fn = sum(label and not pred for label, pred in zip(labels, predictions, strict=True))
    return dict(precision=tp / (tp + fp) if tp + fp else None,
                recall=tp / (tp + fn) if tp + fn else None,
                true_positives=tp, false_positives=fp, false_negatives=fn,
                true_negatives=len(labels) - tp - fp - fn)


def compare_relevance(scoring_model):
    cases = synthetic_relevance_cases()
    outcomes = []
    selector = StatementEvidenceSelector(scoring_model)
    for case in cases:
        pack = selector.select(case.question, case_evidence(case))
        requested = {f"synthetic-{i}" for i in case.selected}
        selected = [unit for unit in pack.units if unit.chunk.chunk_id in requested]
        complete = {unit.chunk.chunk_id for unit in selected} == requested
        outcomes.append(dict(case_id=case.case_id, category=case.category, relevant=case.relevant,
            selected_ranks=[i for i, unit in enumerate(pack.units, 1) if unit in selected],
            A_lexical=complete and legacy_anchor_guard(case.question, selected),
            B_lead_rank=complete and lead_rank_guard(case.question, selected, pack.units, scoring_model),
            C_veto_only=complete and selection_is_relevant(case.question, selected, pack.units)))
    labels = [row["relevant"] for row in outcomes]
    return dict(cases=len(cases), positives=sum(labels), negatives=len(labels)-sum(labels),
                metrics={mode: relevance_metrics(labels, [row[mode] for row in outcomes]) for mode in ("A_lexical", "B_lead_rank", "C_veto_only")},
                outcomes=outcomes)
