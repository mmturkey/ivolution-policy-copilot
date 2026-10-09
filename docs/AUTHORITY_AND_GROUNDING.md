# Authority and Claim Grounding

Run command examples from the repository root. Files under `evaluation/private/`
are user-supplied local inputs, not shipped fixtures. Prepare the benchmark and
ingested chunk JSONL before running these diagnostics; model-backed commands also
require the [README model setup](../README.md#local-model-prerequisites).

Document metadata is parsed locally from labelled `Document`, `Version`,
`Effective`, and `Owner` fields or `metadata.document_metadata`. Parsing is
independent of chunk suffixes. Invalid fields become unavailable, not guessed.
Numeric dotted versions and ISO effective dates are supported.

The API stores a catalogue with each atomic retrieval state. The benchmark
passes its full chunk corpus to the generation service. Direct callers can use
`GroundedGenerationService(generator, authority_chunks=chunks)`. Without a full
corpus, only supplied evidence can establish authority.

Resolution groups documents through both normalized document-name and filename
aliases. Metadata titles do not replace filename family identity. Explicit
replacement has priority, followed by comparable metadata. When filenames
clearly identify the same family with exactly one active document and marked
obsolete documents, a marker fallback is permitted only without contrary
authority evidence. It reports `filename_supersession`; identified explicit
replacement reports `explicit_supersession`. Historical/date-scoped queries
do not use the current-policy marker fallback. Metadata
selection requires matching families, compatible owners, unique effective
dates, and versions increasing with those dates. Future policies cannot win a
current query. Duplicate contradictory metadata is unresolved. Dates are
interpreted as effective-from dates, not evidence of an expiry date.

An ISO date scopes historical authority. A year alone is unresolved if authority
changes within that year. Multiple years/ranges cannot be resolved by this
small parser. Ambiguity produces conflict. If the selected document has no
retrieved answer evidence, the service refuses rather than using obsolete
content. Metadata remains authority evidence; pure metadata chunks are excluded
from generation. When a metadata chunk also contains a rule, only the rule text
is passed onward. Selecting authority does not automatically cite metadata.

Grounding splits sentences and selected independent conjunction clauses, then
checks each claim against individual cited evidence statements. Material-token
normalization handles a few common inflections. Numbers, ISO dates, common
value/unit pairs, and negation must agree within the supporting statement.
Equally relevant opposite-polarity statements fail closed. The configurable
lexical threshold now applies per claim, with a default of 0.65; it is a
heuristic support signal, not calibrated confidence or semantic entailment.
The temporary 0.30 whole-answer default has been removed.

`GroundingAssessment` reports support, a controlled reason, per-claim results,
and whether missing citations can be repaired without changing wording. A separate
bounded repair planner now also considers conservative rewrite candidates (below).
Citation repair keeps identical text; rewrite repair applies additional coverage
guards. Both share one attempt and revalidate citations and the unchanged final
grounding rules. Unresolved authority, missing authoritative values, and polarity
contradictions do not trigger repair.

Limitations: deterministic sentence splitting cannot identify every compound
claim; lexical overlap cannot prove entailment or understand arbitrary
paraphrases, exceptions, actors, obligations, comparisons, or conditional scope.
Complex table relations and unusual units require additional validation.
Family identity inferred from names can be ambiguous. Semantic versions with
prerelease labels and natural-language dates are unsupported. Explicitly dated
historical questions are preferable to ambiguous years. No new model is used.

## User-Run Private Verification

The diagnostic script prints only case IDs, chunk IDs, controlled reasons,
statuses, booleans, counts, and elapsed seconds. It does not write reports.
The generation check invokes local Ollama and may be slow.

```powershell
# Run from the repository root.
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'

.\.venv\Scripts\python.exe scripts/diagnose_generation.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --check authority

.\.venv\Scripts\python.exe scripts/diagnose_generation.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --check generation `
  --ollama-base-url http://localhost:11434

.\.venv\Scripts\python.exe scripts/evaluate_benchmark.py `
  --benchmark evaluation/private/benchmark.jsonl `
  --chunks-file evaluation/private/real_chunks.jsonl `
  --mode both `
  --ollama-base-url http://localhost:11434
```

Inspect authority choices first. Then inspect grounding reasons and repair
eligibility/call counts. Share only the safe diagnostic records and aggregate
benchmark metrics, never prompts, answers, evidence, or detailed result files.

## Claim Diagnostics

Repeat `--case-id` to select cases. Selection occurs before retrieval/generation;
duplicates are removed, benchmark ordering is preserved, and an unknown ID
fails with a sanitized error before model loading. Without a filter all cases
are diagnosed as before.

Generation diagnostics include initial and repaired outputs under `generations`.
Each claim contains its ordinal, a controlled support reason, citation support,
whether uncited authoritative evidence supports it, and answer-level repair
eligibility. Refused/conflict model outputs contain no claim diagnostics.

The `cited` and `authoritative` fields report the same metrics separately:
lexical score/pass, numeric consistency, date/unit consistency, combined value
consistency, polarity consistency, best selected candidate ID, best actually
supporting chunk ID, and tied-candidate count. Scores use existing material-token
normalization. No text, tokens, document values, dates, filenames, or paths are
emitted. These are deterministic heuristic diagnostics, not semantic entailment.

Hard-check flags inspect selected candidates even below the acceptance
threshold, helping distinguish relevance failures from value/polarity failures.
With semantic grounding enabled and lexical support weak, candidates are selected
by semantic score; otherwise by lexical overlap. `lexical_score` always reports
the maximum lexical overlap, not the overlap of the semantic candidate.
No available candidate produces null score/hard-check flags. No numbers/dates/
units in a claim makes the respective consistency check vacuously true.
Numeric and date/unit flags can each pass on different tied statements, so
`value_consistent` additionally checks them together on one statement; production
support is always taken directly from the shared grounding assessor. A best
candidate is not necessarily supporting evidence. Ties use deterministic
chunk-ID ordering for display; polarity checks cover all equally best statements.

The scorer is also injected into diagnostics, so their support decision matches
the service configuration. Diagnostics never become an independent acceptance rule.

## Optional Local Semantic Support

`SemanticSupportScorer.score(claim, statements)` is a small injectable protocol.
`EmbeddingSemanticScorer` computes cosine scores using the existing dense encoder,
`sentence-transformers/all-MiniLM-L6-v2`. Grounding does not load models. The API
stores the scorer alongside each atomic index/catalogue; benchmark and diagnostic
workflows share one encoder instance between retrieval and grounding. No new
dependency, NLI model, external inference API, or persisted text cache is added.

Lexical overlap stays at 0.65. Semantic support is opt-in via
`--semantic-threshold` in both workflows, or `RAG_SEMANTIC_THRESHOLD` in the API.
Direct callers inject `semantic_scorer` and `min_semantic_score`. Leaving the
threshold unset retains lexical-only decisions. A scorer without a threshold
does not activate fallback.

Strong lexical candidates retain the existing checks. If their hard gates fail,
semantic similarity cannot rescue the claim. Otherwise, when lexical support is
weak, the highest semantic candidates must exceed the configured cutoff AND
pass the same numeric/date/unit/value and polarity gates within a supporting
statement. Equally best conflicting polarities fail closed. Invalid scores,
scorer failures, and input exceeding the real encoder token window fail closed
with `semantic_unavailable`. Authority filtering and conflict detection run
before generation/grounding; invalid citations remain invalid. The Boolean
`answer_is_supported` wrapper supports the same optional injected scorer.

All claims must be supported. Unchanged-answer citation repair requires every
claim to have safe support in authoritative evidence. The separate rewrite planner
can propose one wording repair without changing the final support decision.
Neither unsafe similarity nor unestablished obsolete evidence enables repair.

Diagnostics add `semantic_score`, `semantic_pass`, and
`support_path` (`lexical`, `semantic`, or `none`) to both evidence views. A null
semantic score means the fallback was disabled, unnecessary, or unavailable;
`semantic_pass` indicates only the similarity cutoff, NOT hard-gate success.
No claim/evidence text or source values are emitted.

## Synthetic Calibration

Run locally with cached weights, without Ollama:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe scripts/calibrate_semantic_grounding.py
```

This script uses 16 built-in synthetic pairs only and emits category names,
scores, booleans, support paths and controlled reasons. It tests paraphrases,
reordering, synonyms, active/passive, summaries, shared vocabulary, wrong rules
and actors, polarity, numbers, dates, units, partial/multiple claims, and obsolete
citations after catalogue filtering. No private case labels are used.

Measured with the existing cached MiniLM encoder:

| Synthetic category | Cosine | Expected support |
| --- | ---: | --- |
| Paraphrase | 0.5432 | yes |
| Reordered | 0.8750 | yes |
| Synonyms | 0.7457 | yes |
| Passive | 0.9263 | yes |
| Summary | 0.8585 | yes |
| Close paraphrase | 0.9528 | yes |
| Shared vocabulary | 0.6746 | no |
| Wrong rule | 0.6799 | no |
| Wrong actor | 0.8927 | no |
| Opposite polarity | 0.7453 | no |
| Changed number | 0.8690 | no |
| Changed unit | 0.8771 | no |
| Changed date | 0.9997 | no |
| Partial support | 0.7658 | no |
| Multiple claims | 0.7831 | no |
| Obsolete version | 0.9120 | no |

There is NO clean separating threshold, even among examples without value or
polarity contradictions. Consequently no production default is justified.
0.92 is a conservative trial cutoff above the measured wrong-actor similarity,
not a validated universal threshold or probability. It sacrifices paraphrase
recall. At this trial cutoff, real grounding accepted 3/6 positives and rejected
6/10 negatives: 9/16 correct, exactly the lexical-only baseline. It added no
false positives but also no recovered positives on these pairs. Wrong-rule,
wrong-actor, shared-vocabulary and partial-support false positives already pass
the lexical path and remain unresolved; changing that path is outside this
secondary-signal change. The synthetic suite is small and not a generalization
guarantee. Fake-scorer unit tests verify fallback mechanics, not model accuracy.

This is lightweight deterministic grounding plus optional local relevance,
NOT semantic entailment. Negation scope, actor/obligation distinctions,
exceptions, missing conditions and compound claims remain limitations. Do not
interpret this implementation as evidence of private-benchmark improvement.

The semantic-support experiment is concluded as limited/unsuccessful. It remains
disabled by default and must not be enabled in production on the strength of
this calibration. The opt-in infrastructure is retained for isolated experiments,
not further threshold tuning against private case labels. Lexical overlap stays
at 0.65.

## Evidence-Aligned Generation Style

The initial generation prompt now requests short, natural employee-facing
sentences, one factual rule per sentence. Important nouns, verbs, actors, policy
terminology, conditions, exceptions, negation, numbers, dates and units should
remain close to the supporting statement without copying long passages.
Unnecessary synonyms, stylistic paraphrasing and unsupported filler are omitted.
Inadequate evidence still requires refusal; unresolved precedence still requires
conflict rather than guessing.

The existing JSON schema is unchanged: `answer` is a string and
`citation_chunk_ids` is a flat list. The model identifies direct support for each
sentence and returns the union of required IDs in that list. IDs are not inserted
into answer text. The assessor checks every claim against the cited evidence;
this is not a new per-claim citation schema or an exact claim-to-citation UI map.

Synthetic examples, evaluated with semantic support disabled and overlap 0.65:

| Evidence | Heavily paraphrased answer: unsupported | Concise aligned answer: supported |
| --- | --- | --- |
| Employees receive annual leave. | Staff obtain annual vacation. | Employees receive annual leave. |
| Staff can work remotely with manager approval. | Employees may work from home after their supervisor approves. | Staff can work remotely with manager approval. |
| Submit expense receipts to finance. | Send proof of expenditure to the finance team. | Submit expense receipts to finance. |

These are manually specified synthetic outputs, not measured 8B generations.
They demonstrate compatibility with the unchanged verifier, not a measured
increase in model answerability. No Ollama or private evaluation was run.

The prompt-only experiment retained citation-only repair. Its targeted real-model
diagnostic did NOT demonstrate improved coverage: legitimate paraphrases remained
unsupported and some cases became less aligned or introduced polarity conflicts.
These observations are user-reported safe diagnostics, not a private evaluation
run by this agent. No further prompt-only tuning is claimed to solve the problem.
The bounded rewrite change described below supersedes citation-only eligibility;
the initial concise/source-aligned instructions are retained without an accuracy
claim. There is still no second verifier or third generation call.

Synthetic tests cover individually supported atomic claims, full citation
coverage, unknown citations, negative polarity, numbers, dates, units and an actor
change from Finance to a travel agency. The existing verifier does NOT reject all
actor changes: replacing Finance with Payroll in an otherwise identical sentence
retains 0.75 lexical overlap and currently passes. A strict expected-failure test
records this known limitation. Prompt instructions are not an acceptance guard
and do not solve actor/condition/exception reasoning. Production grounding rules
and thresholds are unchanged by this prompt-only revision.

## One Bounded Evidence-Aligned Repair

`app/generation/repair.py` contains a repair planner separate from acceptance.
`GroundedGenerationService` performs initial generation, then either refuses,
answers, or uses the existing single retry as `citation` or `rewrite`. The call
counter is local to each request and enforces at most two calls, including failed
or malformed calls; no shared mutable diagnostic state is added to the service.

Rewrite eligibility requires answered initial output, valid citations, completed
non-conflicting authority and conflict checks, available authoritative answer
evidence, and an `insufficient_claim_support` wording failure. Every original
claim must independently nominate an answer statement:

- Select the most lexically relevant statements by ranking only, with no lowered
  acceptance or repair overlap threshold.
- Path A: require nonempty rule-word anchors and ALL original anchors present
  in an unambiguous best candidate. Repair-only normalization handles a small
  explicit set of common inflections and letter-to-letter hyphens/underscores.
  Numbers, units, named actors, generic actions and broad modifiers remain
  excluded from anchors. Candidate search uses answer text, not filenames or
  section headings.
- Every equally best candidate must pass numeric, ISO date/unit, combined value
  and polarity checks on the same statement. Different recognizable subjects
  and different explicit condition/modal markers block the retry.
- Path B: when anchors are empty or have no usable source match, require exactly
  ONE authoritative body statement sharing at least one original material token
  and passing all hard gates. No positive shared token means no identified
  candidate, not permission to pick the only document. All positive-overlap,
  hard-compatible body statements count as plausible, even if a second one is
  lower ranked. Duplicate statements in different chunks count separately and
  block this fallback. No lower overlap cutoff is introduced.
- Distinct matching-anchor best statements are ambiguous for Path A. Identical
  anchored statements can retain their existing multiple chunk IDs. A partially
  matched rule with an unexplained extra anchor (for example `leave payouts`)
  is not treated as anchor-free and cannot bypass completeness via Path B.
- If any claim has no safe plausible candidate, refuse the whole answer without
  repairing only its supported portion.

The original `no_rule_anchor` label conflated empty anchors and failure of the
all-anchors subset test. `Staff obtain 24 days` loses all anchors through filtering;
`Staff obtain annual vacation` retains `vacation`, but the source retains `leave`.
Missing singular/plural normalization could lose `entitlements` versus
`entitlement`, while `.isalpha()` discarded hyphenated tokens such as
`carry-over`. Ordinary commas/full stops were not the cause. Finance/Payroll and
broad modifiers are intentionally excluded, so those words alone cannot establish
rule identity. Some excluded actions such as `work` also carry meaning, which is
why the fallback additionally guards recognizable predicate families.

Synthetic contrasts now justify both paths: `Staff obtain yearly leave` has a
matching rule anchor and uses Path A; `Staff obtain annual vacation` has no raw
matching rule anchor but can try Path B with one compatible body statement.
`Staff obtain 24 days` can similarly try a unique quantity-preserving repair.
Two compatible statements block Path B. A shared generic word may spend the
single retry, but cannot justify accepting a changed topic. `Dental care is free`
with no lexical connection still has no candidate. These are candidate-availability
heuristics, not support or entailment, and were not chosen using private labels.

Diagnostic `best_candidate_count` measures lexical candidates including headings
and table metadata. Repair intentionally searches body statements only and, for
Path B, counts all hard-compatible positive-overlap candidates. These counts
are not interchangeable; a displayed best count of one alone is insufficient.

Unproven lone obsolete markers are excluded from retry evidence. A marked
document requires a positive per-document catalogue selection before it can
appear in the repair prompt/citations. Comparable metadata overriding a
misleading marker and historically applicable versions remain eligible; nothing
is inferred by blindly treating filenames as stronger than metadata. Metadata-only
chunks are not added to answer evidence.

The rewrite prompt may change wording but requires all original claims in the
same order, concise source terminology, preserved factual meaning and direct
authoritative citations, with no new facts or version values. It requires refusal
when the whole answer cannot safely be reconstructed.

After the one retry, parse the existing schema, validate citations against retry
evidence and rerun the complete existing `assess_grounding` against the original
filtered authoritative evidence with unchanged configuration. Lexical overlap
remains 0.65 and semantic support remains disabled by default. Authority/conflict
decisions and question/evidence scope are unchanged between calls.

Additional rewrite coverage guards require the same claim count and order,
original candidate chunk support for each claim, the SAME complete normalized
meaning-anchor set (no added or dropped material rule words), unchanged
numbers/date-unit values in both directions, polarity, recognizable subject and
explicit condition/modal markers. Dropping, duplicating, reordering or adding
claims/values fails closed. The coverage guard permits the narrowly scoped phrase
equivalence `annual/yearly vacation` to `annual/yearly leave`; it does NOT map bare
`vacation` to medical or other leave. Recognizable predicate families must agree
(receiving hours is not working hours), and alphanumeric entity tokens must be
preserved. This uses local deterministic rules, not a semantic model or score.
Citation-only repairs still require identical answer
text. Any failed grounding/coverage, invalid citation, malformed output, refusal,
or reported conflict on retry stops without a third call.

These guards are deliberately conservative and are NOT a proof of unchanged
meaning. Candidate ranking, simple subject parsing, exact condition markers,
sentence splitting and the existing final lexical verifier cannot resolve all
semantic ambiguities, actor changes, exceptions or compound propositions. Existing
lexical false positives remain documented. Successful synthetic scripted repairs
demonstrate mechanics, not measured 8B/private-benchmark improvement.

User-run diagnostics now additionally emit only controlled fields:
`repair_attempted`, `repair_type` (`citation`, `rewrite`, `none`),
`initial_grounding_reason`, `final_grounding_reason`, and `generation_calls`.
`repair_eligibility_reason` additionally explains the planner decision with a
controlled code: `anchor_match`, `unique_candidate_fallback`, `ambiguous_candidate`,
`no_candidate`, or `hard_gate_failure`, without exposing source values. Existing
citation-only/not-applicable codes remain for those paths. A failed hard gate
is reported before an anchor mismatch; the separate existing claim diagnostics
retain numeric/date-unit/value/polarity booleans.
Initial and repaired claim metrics remain separate. After a retry, no further
repair eligibility is reported. Model refusal reasons/errors and all generated
answer, claim, question, evidence and value text remain excluded from diagnostic
output.

## Cross-encoder support experiment (disabled)

The final synthetic experiment reuses `cross-encoder/ms-marco-MiniLM-L-6-v2`
through `CrossEncoderSupportScorer`, which accepts the existing reranker's
`scoring_model` by dependency injection. It loads no model itself. Scores are
raw relevance scores, not probabilities or logical entailment judgments.

The experiment lives in `app/evaluation/cross_encoder_support.py`; production
generation, retrieval, configuration, and `grounding.py` do not import it. There
is no production cross-encoder support flag or default threshold. Lexical support
remains at 0.65, and the prior bi-encoder support experiment remains disabled.

Sixty fixed synthetic pairs cover paraphrases and adversarial negatives, with
40 calibration and 20 validation pairs. The predeclared criterion requires zero
false positives, at least 80% recall, and an additional true positive over guarded
lexical on each split. The threshold is selected using calibration only.
This criterion was not met. The exploratory combined rule improved synthetic
recall but retained lexical false positives and conservatively rejected several
valid grammatical transformations. It is not enabled or tuned further.

The experimental decision combines the unchanged 0.65 lexical threshold with an
explicit raw-score threshold, behind authority/citation checks and stricter
repair-derived hard gates. Condition payloads are compared as well as markers.
Each claim must pass on a cited authoritative body statement. Support elsewhere
only returns the existing citation-repair eligibility; the experiment never
performs generation or adds another repair call. Long model inputs and invalid
scores fail closed. No private evaluation or Ollama is involved.

See [the measured synthetic report](CROSS_ENCODER_SUPPORT_EXPERIMENT.md) for
distributions, all candidate thresholds, baseline versus incremental errors,
and limitations. Reproduce locally using cached model weights only:

```powershell
.\.venv\Scripts\python.exe scripts/calibrate_cross_encoder_grounding.py `
  --report docs/CROSS_ENCODER_SUPPORT_EXPERIMENT.md
```
