# Optional Arabic query translation

The authenticated `POST /query` endpoint calls `RagService.query`. After the existing blank/length and index-readiness checks, this service detects Arabic script and optionally translates the working query. The original request question remains available to the caller and UI; neither the request nor the response schema is rewritten.

## Processing and compatibility

`contains_arabic_script` checks Unicode letter/mark categories and Arabic Unicode names, with an ASCII fast path. It recognizes Arabic diacritics, presentation forms, and mathematical Arabic letters. Digits (including Arabic-Indic and Eastern Arabic-Indic digits), punctuation, and unrelated scripts alone do not trigger translation. This is script detection, not a classifier for distinguishing Arabic from other languages using Arabic letters.

`QueryTranslationService` sends exactly one non-streaming `/api/generate` request, using the existing `OllamaGenerator` transport and `OllamaConfig`. A separate system instruction constrains translation; the question is JSON-encoded as untrusted content with readable Arabic characters (not Unicode escape text). No retries or silent untranslated fallback are used. The output must be a bounded, nonempty, single-line English-text candidate, without Arabic script, control characters, JSON/Markdown wrappers, or obvious commentary prefixes. Latin identifiers containing hyphens/underscores, uppercase acronyms, and ISO dates from the original query must also remain intact. These checks establish structural usability and reference preservation, not full semantic correctness.

The resulting English query enters the original pipeline:

1. BM25 keyword search and dense embedding search.
2. Reciprocal rank fusion (`rrf_k=60`) and cross-encoder reranking.
3. Existing authority/conflict handling, evidence selection, optional neighbor expansion, and completeness checks.
4. Existing grounded generation, citation validation, and refusal logic.
5. Post-validation SSE (`status`, `answer_delta`, `citation`, `complete`).

English queries skip the translation service method entirely. Their generation request payload and number of generation calls are unchanged. No indexed documents, embedding models, indexes, ranking weights, thresholds, or evidence/citation algorithms are changed.

Answers remain in the existing language. The default extractive mode only selects evidence IDs and constructs exact-source English answers. Freeform grounding also relies on English lexical/negation checks. An Arabic answer instruction would conflict with those contracts, so no answer-language instruction or final-answer translation call is added.

## Configuration

```env
ARABIC_QUERY_TRANSLATION_ENABLED=true
ARABIC_TRANSLATION_MODEL=
ARABIC_TRANSLATION_TIMEOUT_SECONDS=30
```

An empty or whitespace-only model setting reuses `OLLAMA_MODEL` (repository default `llama3:8b-instruct-q4_K_M`). A separate model must already be installed in the configured local Ollama instance. The existing model-init service only installs the generation model; no automatic translation-model download is added. Timeouts must be finite and greater than zero.

For a host PowerShell launch, set the variables before starting/restarting the API:

```powershell
$env:ARABIC_QUERY_TRANSLATION_ENABLED = 'true'
$env:ARABIC_TRANSLATION_MODEL = ''
$env:ARABIC_TRANSLATION_TIMEOUT_SECONDS = '30'
```

To restore original processing for every query, set `ARABIC_QUERY_TRANSLATION_ENABLED=false` and restart the API. Host launches do not automatically read `.env`. Docker Compose already passes `.env` through `env_file`; update it and recreate the API container to apply changes. CPU-only translation may require a larger timeout.

Translation timeouts, missing models, invalid envelopes, and unusable output return a sanitized HTTP 503 before any retrieval or SSE output. Invalid original questions retain HTTP 422; a missing index retains HTTP 503 without calling translation.

## Diagnostics and privacy

One `query_translation` INFO record contains `arabic_script_present`, `translation_applied`, `translation_seconds`, `translation_status` (`bypassed`, `disabled`, `succeeded`, `failed`), `translation_model`, and `translation_llm_calls`. Enable the module logger or configure a structured logging formatter to retain these fields. Direct Python callers can supply a fresh `TranslationDiagnostics` object through `query(..., translation_diagnostics=trace)`; it is populated even on translation failure. These diagnostics cover valid, retrieval-ready queries. Query/translation content is not logged or added to API responses. Diagnostic state is call-local.

## Tests and separate Arabic evaluation fixtures

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests/unit/test_query_translation.py tests/integration/test_query_translation_runtime.py -q
```

`evaluation/examples/arabic_query_translation.jsonl` contains eight separate synthetic Arabic cases with reference translations: Modern Standard Arabic, Egyptian dialect, diacritics, mixed terminology (VPN/SSO/MFA/HR/API), roles, identifiers, dates, numbers, negation, conditions, and injection text treated literally as content. Unit tests mock these outputs. They test routing and safeguards, not a real model's Arabic proficiency. Existing English datasets and evaluation logic are unchanged.

Example reference pairs:

| Query | Mocked reference translation |
|---|---|
| هو أنا ليا كام يوم إجازة في السنة؟ | How many annual leave days am I entitled to? |
| ينفع أدخل على VPN من غير MFA لو SSO مش شغال؟ | Can I access the VPN without MFA if SSO is not working? |

For live validation, run these inputs against the local configured model and review meaning, negation, conditions, names, and identifiers against the references; exact wording need not match. Real translation quality and added inference latency depend on the model and host. Structural validation cannot prove semantic fidelity or complete resistance to prompt injection. Remaining Arabic proper names/identifiers or multiline output are rejected conservatively. Languages other than Arabic that use Arabic letters may also be routed to this translator.
