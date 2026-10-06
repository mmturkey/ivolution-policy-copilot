"""Gold/filter overlap audit: emit identifiers and counts, never evidence content."""

from collections.abc import Sequence

from app.evaluation.benchmark import BenchmarkCase
from app.ingestion.documents import DocumentChunk
from app.retrieval.boilerplate import mark_boilerplate


def audit_gold_evidence(cases: Sequence[BenchmarkCase], chunks: Sequence[DocumentChunk]) -> dict:
    """Report current automatic exclusions; aggregate gold counts are unique IDs."""
    available = {chunk.chunk_id for chunk in chunks}
    gold = {chunk_id for case in cases for chunk_id in case.relevant_chunk_ids}
    if not gold <= available:
        raise ValueError("Gold evidence references missing chunks.")
    excluded = {chunk.chunk_id for chunk in mark_boilerplate(chunks)
                if chunk.metadata.get("retrieval_excluded") is True}
    overlaps = []
    affected, required, acceptable = set(), set(), set()
    for case in sorted(cases, key=lambda case: case.id):
        for overlap_type, ids, counted in (
            ("required", case.required_chunk_ids, required),
            ("acceptable", case.acceptable_chunk_ids, acceptable),
        ):
            matched = sorted(set(ids) & excluded)
            if matched:
                affected.add(case.id)
                counted.update(matched)
                overlaps.append({"case_id": case.id, "overlap_type": overlap_type,
                                 "overlapping_chunk_ids": matched, "overlapping_chunk_count": len(matched)})
    return {"overlaps": overlaps, "aggregate": {
        "affected_benchmark_cases": len(affected),
        "required_gold_chunks_filtered": len(required),
        "acceptable_gold_chunks_filtered": len(acceptable),
    }}
