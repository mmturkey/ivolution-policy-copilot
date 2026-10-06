"""Metadata-only user-run diagnostics for bounded neighbor expansion."""

from dataclasses import asdict


def diagnose_neighbor_cases(cases, retriever, catalog, expander, *, top_k):
    rows = []
    for case in cases:
        retrieved = retriever.search(case.question, top_k=top_k)
        authority = catalog.resolve(case.question, retrieved)
        expanded = expander.expand(case.question, authority.evidence, catalog)
        rows.append({"case_id": case.id, **asdict(expanded.diagnostics)})
    return {"cases": rows, "aggregate": {
        "case_count": len(rows),
        "neighbor_added_count": sum(row["neighbor_added_count"] for row in rows),
        "authoritative_candidate_count": sum(row["authoritative_candidate_count"] for row in rows),
        "non_seed_retained_count": sum(row["non_seed_retained_count"] for row in rows),
        "non_seed_omitted_count": sum(row["non_seed_omitted_count"] for row in rows),
        "merged_candidate_count": sum(row["merged_candidate_count"] for row in rows),
        "neighbor_rediscovered_count": sum(row["neighbor_rediscovered_count"] for row in rows),
        "neighbor_skipped_boilerplate_count": sum(row["neighbor_skipped_boilerplate_count"] for row in rows),
        "neighbor_skipped_boundary_count": sum(row["neighbor_skipped_boundary_count"] for row in rows),
        "deduplicated_count": sum(row["deduplicated_count"] for row in rows),
        "mean_expansion_seconds": sum(row["expansion_seconds"] for row in rows) / len(rows) if rows else 0.0,
    }}
