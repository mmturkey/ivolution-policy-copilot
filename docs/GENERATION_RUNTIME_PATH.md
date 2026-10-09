# Production Coverage Runtime

This trace uses source inspection and synthetic public-service tests only. It does
not establish private benchmark performance. No new coverage heuristics or support
rules were added in this pass.

## Call Graph

1. `app/api/routes/query.py` calls `RagService.query()` (also used directly by
   local callers). `RagService.ingest()` installs `RetrievalState`, including the
   authority catalogue and `selector_for_retriever()`'s statement selector. Query
   passes these same instances to `GroundedGenerationService.answer()`.
2. `answer()` resolves authority/version scope before selection. Its existing
   explicit-comparison and neighbor branches are unchanged.
3. `StatementEvidenceSelector.select()` calls `extract_evidence_units()`,
   `focus_table_units()` / `project_table_units()`, and
   `suppress_redundant_fragments()`. The existing cross-encoder ranks statements.
4. The selector determines `dominant_document()` / `prerequisite_document()`
   before `deduplicate_prerequisites()`. Recognizable equivalent external
   prerequisites become optional corroboration groups; they cannot replace the
   dominant prerequisite in the required plan.
5. **`plan_candidate_coverage()` owns creation of the canonical `CoveragePlan`.**
   It detects intent, derives draft groups, checks direct sections and material
   comparison differences, then allocates representatives within the existing
   statement/character budgets. `section_coverage.representative()` chooses the
   primary rule over a standalone caveat; `difference_bearing()` uses
   `business_rule_text()` to disregard explicit control/version wording. These
   existing semantic decisions have not changed in this pass.
6. `pack_ranked_units()` reserves the plan's required representatives before
   filling remaining slots. `EvidencePack` retains that exact plan object.
7. `EvidencePack.__post_init__()` supplies compatibility views:
   `candidate_coverage_groups` is `plan.groups`; `coverage_groups` is
   `plan.mapped_groups(units)`. Mapping clips membership and checks availability,
   but retains the original immutable `CoverageDecision` by identity.
8. `build_extractive_prompt()` receives that plan. `plan.evidence_ids()` assigns
   E1-E6 in pack order; `plan.prompt_rows()` exposes reserved representatives for
   required groups, not all interchangeable section members. Its legacy helper
   fallback is not used by the production selector path.
9. The model returns strict structured IDs. `select_evidence_ids()` decodes them
   with the same plan mapping. Existing relevance vetoes run unchanged.
10. `complete_selection()` fills missing required groups from the planner's
    reserved representatives. It never selects a different representative merely
    because that statement ranks earlier. Model refusal remains a refusal;
    missing reserved evidence remains incomplete rather than being substituted.
11. `construct_extractive_answer()` or `construct_comparison_answer()` validates
    the selected source statements and constructs the final answer/citations.
    Grounding, authority, citation validation and the 0.65 threshold are unchanged.

## Required Flag Ownership

- Draft `CoverageGroup` constructors and planning-time `replace()` calls can set
  `required` while `CoverageDecision.planned` is false.
- The final allocation in `plan_candidate_coverage()` creates one immutable
  `CoverageDecision(required, reason, reserved_unit_ids)` for each planned group.
  Optional corroboration decisions are included in the same plan.
- `CoverageGroup.required`, `.reason`, and `.reserved_unit_ids` are views of that
  decision, not independently reconstructed fields.
- `CoveragePlan.mapped_groups()` copies only membership/completeness, preserving
  decision identity. `curated_coverage_groups()` is a compatibility projection.
- `coverage_prompt_rows()` serializes that same flag and representative mapping.
  `complete_selection()` consumes it. Comparison validation can reject invalid
  pairs but does not promote optional/non-material pairs to required.

## Reproduced Divergences

Before this pass, planning reserved the primary rule but prompt mapping exposed
every section member as equivalent. Completion then chose the first pack-ranked
member, allowing a higher-ranked frequency caveat to displace the reserved primary
when the model selected another section. Helper tests that already selected the
primary did not exercise this handoff.

Separately, `ObservedGenerator.generate()` in the diagnostic script reconstructed
an extractive answer directly from raw IDs, before the service's completion and
comparison rendering. The diagnostic combined final status/citations with claim
counts for this incomplete intermediate answer. It now observes
`GenerationDiagnostics.final_selected_unit_ids` after completion and diagnoses
each final selected unit against its own cited source, preserving version scope.
The selector observer also forwards boilerplate exclusions.

The synthetic public path already preserved classification required flags,
dominant prerequisite ownership, and comparison materiality before these changes.
Those three suspected bugs were not reproduced; their algorithms were not changed.

## Regression Boundary

`tests/integration/test_generation_runtime.py` invokes real `RagService.ingest()`
and `query()`, the actual selector/planner, real authority catalogue, prompt,
strict ID parser, completion, and final verifier. Only ingestion/retrieval/model
dependencies use deterministic synthetic fakes. Tests assert plan and decision
identity, required counts after E mapping, exact representatives, comparison
slots, dominant prerequisites, unchanged refusal, and final diagnostic agreement.
No PDFs, private cases, network models or Ollama are needed.
