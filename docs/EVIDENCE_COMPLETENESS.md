# Evidence Completeness

This production change concerns statement packing and extractive ID selection,
not retrieval ranking or grounding acceptance. It uses synthetic tests only;
there is no new private benchmark measurement or real-model accuracy claim.

## Selection

- `detect_query_intent()` returns deterministic broad, requested-facet,
  comparison, historical, and table hints. `is_broad_question()` recognizes
  open-set copular/availability, applicability and provide/offer question shapes,
  not just explicit list/overview words. Scalar count/amount/time questions,
  named/ordinal classification members and word-definition questions are not
  broadened. Whole-policy version comparisons are broad; named-field comparisons
  remain focused. These are allocation hints, not support decisions.
- The existing cross-encoder scores the question and statement jointly, once.
  Negative raw scores remain eligible; no absolute acceptance cutoff is added.
- Identical normalized statements in the same document/section/scope are deduplicated.
  Different values, conditions, exceptions, and versions are not merged.
- `dominant_document()` aggregates relative relevance as the sum of reciprocal
  global statement ranks, capped at five distinct statements per source. A source
  needs at least three candidates and a 1.5x aggregate lead to receive a reservation.
  Score offsets (including negative scores) do not affect this allocation.
- `pack_ranked_units()` reserves up to five of six slots for such a dominant source.
  Broad queries cover its distinct sections before repeating a section, even
  outside the old 0.25 near-tie margin. Other sources must add a requested subject
  not covered by the dominant source. Explicit comparisons and conjunction queries
  with independently represented subjects bypass this single-source reservation.
  Without clear dominance, the existing relevance/near-tie behavior remains.
- The default remains six statements, with existing statement/token/character
  limits. Matched comparison pairs are packed together or not at all.
- `focus_table_units()` delegates to `project_table_units()`. Normalized generic
  column semantics distinguish definitions/criteria, classification, response,
  updates, escalation, amount and timing. A definition query gets row identity and
  definitions, not unrelated response/update/escalation fields; a response query
  gets the corresponding response field. Unknown/qualification fields and explicitly
  conditional cells are retained conservatively. Original ingestion/index rows stay
  intact. Views contain `row_key`, `projected_fields`, header/value records,
  `original_row_record`, table reference and original row index; the evidence unit
  still holds its original chunk, pages and citation identity.

## Deterministic Coverage

The production selector now calls `plan_candidate_coverage()` on the ranked,
deduplicated candidate set BEFORE allocating E1-E6. Broad dominant-source questions
receive directly relevant section groups, unnamed classification overviews receive projected
row groups, and qualification questions receive distinct prerequisite groups.
High-confidence row/rule groups precede general section groups. The planner reserves
actual units within statement/character limits, allowing groups to share an already
reserved representative. `pack_ranked_units()` first honors those reservations,
then fills the remaining capacity using existing relevance/dominance preferences.

`candidate_coverage_groups` retains the complete pre-pack plan, including groups
not reserved because of the budget. `curated_coverage_groups()` transfers existing
requirements to the actual pack. It never silently downgrades a required missing
group or retroactively makes a survivor required. Groups are serialized as IDs,
membership and controlled reasons in
`COVERAGE_REQUIREMENTS_JSON` before the final `EVIDENCE_JSON` prompt block.

After budget allocation, each group owns one frozen `CoverageDecision`. Required,
reason and reserved-unit attributes are read-only properties of this decision,
not separately stored mirrored fields. Clipping
members and mapping E1-E6 preserve the same decision object; a later copy cannot
downgrade a planned requirement through a legacy boolean field. Missing required
members still fail closed rather than becoming optional.

For concept-specific broad questions, section allocation uses the existing joint
question/heading/statement ranking plus title anchors and primary answer language.
Short English plural forms are matched conservatively. Return procedures,
interactions and administrative follow-ups are optional unless directly requested;
follow-up headings remain optional even when their titles repeat the requested
concept. Explicit follow-up requests still permit corresponding requirements.
Within a required
section, a primary answer-bearing rule precedes a standalone caveat. Existing
relevance scores order equivalent types, with source chunk/sentence order as the
secondary signal. Standalone frequency caps are secondary representatives, whereas
qualifications attached to a complete primary statement stay intact. There is no
new raw relevance acceptance threshold.

Qualification recognition combines rule language (requires/must/only/prerequisites,
eligibility assertions, conditional application), participant context and section
metadata; no exact heading is mandatory. Introductory, scope and operational
sections can contribute. Mere eligibility mentions and brochure statements do not
create prerequisites. Unrequested tax-treatment/withholding/accounting facts are
not qualification evidence; actual tax-registration prerequisites remain available.
At most one external-document prerequisite receives a required slot when it adds
a distinct rule, shares a requested subject, and passes the unchanged component-aware
relevance veto. Shared topical vocabulary alone does not make another source's
section required.

Confirmation/status requirements and conditional or temporal application language
also qualify across introductory sections. External exact duplicate prerequisites
are suppressed in favor of the dominant source. A narrowly recognized grammar pair
(`require confirmation before applying` / `may apply only after being confirmed`)
shares a canonical prerequisite key, preserving actor and confirmation qualifiers.
Confirmed-actor/action forms (`Only confirmed users may submit applications` /
`Users may submit applications only if they are confirmed` / `Users must be
confirmed before submitting applications`) also share a key. Polarity, actors,
qualifiers and additional conditions remain significant. A unique multi-rule
source sharing a recognized prerequisite with a single corroborator can retain
the primary-source preference even when the corroborator ranks first. External
duplicates are visible as optional candidate groups, without displacing own rules.
Unrecognized paraphrases remain distinct; this is not semantic entailment. Original
ingestion and index data are not altered.

`suppress_redundant_fragments()` removes exact matches to excluded cell fragments
from the chunk containing a projected table. Retained-cell collisions and qualified
prose are protected. It does not remove original chunks, index data or requested
operational columns. Thus four relevant projected definition rows can be allocated
before distracting acknowledgement/escalation fragments consume the six slots.

After strict model ID/schema validation, `complete_selection()` checks the unchanged
relevance veto and fills missing explicitly required groups using only their already
curated IDs. It rechecks the veto on the completed selection. It never fetches raw
chunks or adds an ID outside the pack. All completed claims still pass the original
grounding and citation checks. A model refusal stays refused; no extra model call
is added. These requirements describe pack completeness, not a proof that the
pack answers every possible aspect of the question.

## Extractive Prompt

The model still returns only strict `status` and `evidence_ids` JSON. It is asked
to select all distinct IDs needed for the whole question, including relevant
sibling sections and both explicitly compared versions. It must refuse if
required information is missing, avoid unrelated facts, and never invent changes
or compute unstated differences. No extra LLM call or repair loop is introduced.

## Version Comparisons

Normal and single-date historical queries use the existing authority resolver
unchanged. Explicit current/prior comparisons use a separate path:

1. Prove current authority using the existing catalogue and safety precedence.
2. Admit retrieved prior rules only from the same proven document family, with
   applicable historical metadata or the existing clear supersession proof.
3. Apply explicit requested version/date scopes; unknown, ambiguous, future,
   or unavailable scopes fail closed. Metadata-only chunks stay out of answers.
4. Mark prior evidence `comparison_only`; it is never a current entitlement.
   For broad comparisons with exactly two already-proven version scopes, expand
   only those scopes from the local authority catalogue, up to 24 total chunks.
   Both versions must have a matching normalized section path; leading ordinals
   are ignored and proven document-name roots can shed version suffixes. Parent
   sections remain significant. Expansion proceeds across matched sections rather
   than consuming the budget in one long section. Revalidate the expanded pool
   using the same authority resolver. Unproven third versions, metadata/header-only
   chunks, flagged boilerplate and post-retrieval excluded IDs cannot enter.
5. Check policy conflicts within each version, rather than mistaking legitimate
   differences between proven versions for an unresolved conflict.
6. Pair matching facets within a proven family: normalized section plus row key
   and projected fields for tables, or a rule fingerprint for prose. A specific
   section containing only one rule per scope can identify that facet even when
   wording/units change. Generic ambiguous sections cannot use this shortcut.
   Multiple same-scope matches are ambiguous and fail closed.
   For broad whole-policy comparisons, the candidate planner marks feasible,
   validated difference-bearing groups in the strongest relevant family required
   BEFORE the model call. Distinct sections precede redundant pairs from a covered
   section. Six slots can therefore represent three two-version differences.
   Equality uses normalized source content, not metadata labels; repeated section
   labels and explicit document-control columns do not make a difference. Numbers,
   signed values, units, negation and mathematical direction remain significant.
   Equivalent purpose text stays optional and cannot displace the reserved differences.
   Standalone supersedes/replaces-version statements and labelled version/effective,
   document-identifier, ownership and control metadata are context, not business-rule
   changes. Only known labels or explicit document-control clauses are stripped
   for materiality; business obligations and unlabelled value/status clauses remain.
   The original statement, chunk and citation data are never rewritten by this filter.
   Within distinct material sections, primary answer-bearing pairs precede standalone
   caveat/frequency pairs. Explicit version-history
   requests retain them. Arbitrary paraphrase equivalence is not inferred.
7. If the model selects either member, include the validated curated counterparts.
   Unselected comparison facets stay optional. Missing/unmatched counterparts
   refuse rather than pulling evidence from the deep pool. The constructor also
   validates pairing defensively, so two unrelated one-sided facets cannot pass
   merely because both version scopes appear.
8. Apply the unchanged deterministic claim/citation checks separately in each
   scope and return exact statements with catalogue-derived provenance labels.

The current rule remains authoritative. Proven historical differences, including
opposite polarity, are allowed only in separate labelled scopes: numeric,
date/unit/value/polarity checks still run within each scope. Scope labels are
authority provenance, not model-generated factual claims. Citations retain the
original filenames, chunk IDs, pages, and section paths.

Comparison expansion requires retrieved substantive evidence from both validated
versions first; it cannot recover an unproven or missing historical scope. It does
not extend single-version neighbor expansion into another version. The neighbor implementation,
configuration, and normal-query behavior are unchanged.

## Limitations

- Intent rules currently recognize English surface forms and common numeric
  version/date forms; they are not a general linguistic parser.
- Dominance is a relative-rank allocation heuristic, not document-topic entailment.
  A badly ranked source can still dominate; synthetic tests are not real-model
  evidence of improved production accuracy.
- Ordinary coverage cannot recover an unretrieved/unpacked rule or guarantee completeness
  beyond the six-statement and character budgets. If there are more classification
  rows than fit, groups cover only represented rows, not the unseen whole table.
- Table projection uses conservative header/cell heuristics, not a schema-aware
  understanding of classification dependencies.
- The comparison path supports current versus provably prior versions, not an
  unrestricted comparison between arbitrary historical/future editions.
- Required-group augmentation only completes structurally identified curated groups.
  It does not prove semantic relevance or completeness for arbitrary questions.
- Candidate prerequisite recognition and difference detection are deterministic
  heuristics, not semantic entailment. Substantially paraphrased equivalent text
  may still appear different; unfamiliar prerequisites or column purposes may be
  missed. Existing rank scores guide allocation but are not calibrated support.
- Groups that cannot fit the six-unit/character budget are explicitly unreserved
  in the candidate plan. This is bounded coverage, not guaranteed whole-document
  completeness; no source content is silently removed from ingestion/indexes.
- Row identity currently uses the first extracted column. Unknown column meanings
  are preserved rather than guessed, so projections can remain broader than desired.
- Comparison matching is deterministic and conservative, not a semantic aligner;
  ambiguous/missing facets can still cause a refusal. Paired versions share the
  same six-slot budget (typically at most three two-version facets).
  Comparison-only catalogue expansion is bounded and requires matching normalized
  paths; renamed sections, large catalogues or ambiguous multi-rule sections can
  still be missed. No additional model, model call or retrieval search is added.
- Existing unscoped diagnostic claim summaries must not be used
  as a semantic measure of differences across version-labelled paragraphs.
  The production comparison verifier checks each version scope independently;
  benchmark grounding audits reconstruct exact source statements and verify
  catalogue-derived labels rather than trusting an answer's status or reason.

The lexical threshold remains 0.65; semantic grounding remains disabled. BM25,
dense embeddings, RRF, chunk reranking, boilerplate handling, ingestion, and
ordinary authority resolution are unchanged. Existing known deterministic
grounding limitations remain; no claim of general entailment or guaranteed
100% production accuracy is made.

## Tests

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
python -m pytest tests/unit/test_completeness_bugfix.py tests/unit/test_final_completeness.py tests/unit/test_candidate_coverage.py tests/unit/test_evidence_coverage.py tests/unit/test_evidence_completeness.py -q
python -m pytest -q
```

Second-pass verification (synthetic only):

- Focused selection/extractive/neighbor/grounding/benchmark regressions:
  218 passed, 1 pre-existing expected failure.
- Complete offline suite: 711 passed, 1 pre-existing expected failure,
  0 failed in 97.86 seconds; process exit code 0.
- The existing Windows pytest temporary-directory cleanup warning
  (`PermissionError`, `WinError 5`) appeared after successful completion.
- No Ollama call, private evaluation, private-data inspection or commit was made.

Third-pass verification (synthetic only):

- Focused suite: 259 passed, 1 pre-existing expected failure.
- Complete offline suite: 752 passed, 1 pre-existing expected failure,
  0 failed in 97.32 seconds; process exit code 0.
- The same Windows pytest cleanup warning appeared after successful completion.
- Added 41 synthetic cases covering open-set/scalar intent, pre-pack row/section
  allocation, cross-section prerequisites, redundant fragments, signed/comparator
  differences, broad paired comparisons, budget visibility and fail-closed coverage.
- No private input, private evaluation, Ollama run or Git commit.

Final focused pass verification (synthetic only):

- Focused suite: 286 passed, 1 pre-existing expected failure in 1.13 seconds.
- Complete offline suite, run once: 779 passed, 1 pre-existing expected failure,
  0 failed in 143.01 seconds; process exit code 0.
- The same nonfatal Windows pytest cleanup warning appeared after completion.
- Added 27 synthetic cases: four required classification rows survive ID mapping
  and one-row model selection; three benefit sections remain required while two
  follow-ups stay optional; five own-source prerequisites survive without an
  external paraphrase or tax filler; purpose-only retrieval expands to three
  cited business-rule difference pairs within the six-slot budget.
- Safety regressions cover bounds, deduplication, original citations, parent-path
  alignment, excluded footers, metadata-only chunks, unproven third versions,
  conflicting authority, unchanged ordinary current-policy resolution and refusal.
- No private input, private benchmark, Ollama call or Git commit.

Bug-fix pass verification (synthetic only):

- Before logic edits: 14 failures and 38 passes across the new regression file
  and the previous final-completeness file. The existing four-row behavior already
  passed; the new single-storage invariant exposed the remaining mirrored flag.
  No current production trace of a `required=false` downgrade was reproduced.
- Removed mirrored storage: only `CoverageDecision.required` is stored. Planning
  may revise draft decisions; post-pack copies retain the finalized decision.
- Added 33 cases covering benefit-labelled follow-ups, primary definitions versus
  frequency caps, confirmed-user/action grammar, dominant prerequisite preference,
  optional corroboration, control metadata, preserved business values/status,
  primary comparison pairs and intact attached conditions.
- Final focused suite: 319 passed, 1 pre-existing expected failure in 2.45 seconds.
- Complete offline suite, run once: 812 passed, 1 pre-existing expected failure,
  0 failed in 327.76 seconds; process exit code 0.
- The known nonfatal Windows pytest cleanup warning appeared after completion.
- Retrieval, model reranking, six-statement budget, neighbor expansion, authority,
  grounding threshold 0.65, refusal policy and citation validation were unchanged.
- No private data inspection, private evaluation, Ollama run or Git commit.
