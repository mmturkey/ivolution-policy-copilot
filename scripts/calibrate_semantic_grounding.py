"""Measure only built-in synthetic pairs; no corpus, benchmark, or generator I/O."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.retrieval.dense import SentenceTransformerEmbeddingModel
from app.generation.grounding import assess_grounding
from app.generation.authority import DocumentAuthorityCatalog
from app.generation.semantic import EmbeddingSemanticScorer
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult

# Labels are synthetic support judgments, not private benchmark outcomes.
PAIRS = (
    ("paraphrase", True, "Staff can work remotely with manager approval.", "Employees may work from home after their supervisor approves."),
    ("reordered", True, "Manager approval is required before remote work.", "Before working remotely, employees must obtain approval from their manager."),
    ("synonyms", True, "Submit expense receipts to finance.", "Send proof of expenditure to the finance team."),
    ("passive", True, "Finance reviews expense requests.", "Expense requests are reviewed by finance."),
    ("summary", True, "Expense claims require receipts.", "Employees submitting expense claims must attach receipts as proof of purchase."),
    ("close_paraphrase", True, "A supervisor must approve remote work.", "Remote work requires approval from a supervisor."),
    ("shared_vocabulary", False, "Finance approves remote work.", "Finance reviews the remote work equipment budget."),
    ("wrong_rule", False, "Finance approves expense requests.", "Finance records expense requests."),
    ("wrong_actor", False, "Managers approve expense claims.", "Employees approve expense claims."),
    ("opposite_polarity", False, "Employees receive annual leave.", "Employees do not receive annual leave."),
    ("number", False, "Employees receive 24 days of annual leave.", "Employees receive 18 days of annual leave."),
    ("unit", False, "The limit is 12 hours.", "The limit is 12 days."),
    ("date", False, "The policy starts on 2031-01-02.", "The policy starts on 2031-02-01."),
    ("partial", False, "All staff may work remotely without approval.", "Staff may work remotely with manager approval."),
    ("multi_claim", False, "Finance reviews expense claims and grants remote work.", "Finance reviews expense claims."),
    ("obsolete", False, "The current leave allowance is 24 days.", "The superseded leave allowance is 24 days."),
)


def measure_pairs(model):
    import numpy as np

    vectors = np.asarray(model.encode([text for _, _, claim, evidence in PAIRS for text in (claim, evidence)]))
    vectors = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
    return [dict(category=category, expected_supported=expected, semantic_score=float(vectors[2*i] @ vectors[2*i+1]))
            for i, (category, expected, _, _) in enumerate(PAIRS)]


def measure_support(model, *, threshold=0.92):
    scorer = EmbeddingSemanticScorer(model)
    records = measure_pairs(model)
    for record, (category, _, claim, text) in zip(records, PAIRS):
        chunk = DocumentChunk(chunk_id="synthetic-0002", text=text,
                              source_filename="synthetic.pdf", source_path="synthetic.pdf")
        items = [RetrievalResult(rank=1, score=1, chunk_id=chunk.chunk_id, chunk=chunk)]
        if category == "obsolete":
            chunk.source_filename = "SYN-002_Leave_Policy_superseded.pdf"
            chunk.source_path = chunk.source_filename
            active = DocumentChunk(chunk_id="synthetic-current-0002", text="The current leave allowance is 18 days.",
                                   source_filename="SYN-001_Leave_Policy.pdf", source_path="SYN-001_Leave_Policy.pdf")
            current = RetrievalResult(rank=2, score=1, chunk_id=active.chunk_id, chunk=active)
            items = DocumentAuthorityCatalog([chunk, active]).resolve("Current leave allowance?", [items[0], current]).evidence
        lexical = assess_grounding(claim, [chunk.chunk_id], items)
        dual = assess_grounding(claim, [chunk.chunk_id], items, semantic_scorer=scorer, min_semantic_score=threshold)
        record.update(lexical_supported=lexical.supported, dual_supported=dual.supported,
                      support_path=dual.claims[0].support_path if dual.claims else "none", reason=dual.reason)
    return records


if __name__ == "__main__":
    for record in measure_support(SentenceTransformerEmbeddingModel()):
        print(json.dumps(record))
