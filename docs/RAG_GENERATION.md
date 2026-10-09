# Grounded Generation

This document describes the original free-form generation milestone. The current
default is extractive evidence-ID selection; see [Extractive Generation](EXTRACTIVE_GENERATION.md).
For current environment and model prerequisites, follow the [README](../README.md).

This historical milestone added local answer generation on reranked `RetrievalResult` evidence. The current application also includes the [API](RAG_API.md), [frontend](../frontend/README.md), and [Docker deployment](DOCKER_DEPLOYMENT.md).

## Architecture

```text
Question
  -> existing retrieval and reranking
  -> top evidence as RetrievalResult objects
  -> prompt with chunk IDs and evidence text
  -> local Ollama generation
  -> citation validation
  -> deterministic grounding check
  -> conflict handling
  -> GroundedAnswer
```

## Ollama Integration

The production adapter is `OllamaGenerator`. It talks to Ollama through the HTTP API at `/api/generate`.

Configuration comes from environment variables:

```text
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:8b-instruct-q4_K_M
OLLAMA_TIMEOUT_SECONDS=600
```

The implementation uses Python standard library HTTP calls, so no new dependency is required.

The local CPU environment example and Compose deployment use 600 seconds. The Python adapter's unset-variable fallback remains 60 seconds. Docker startup uses a real inference warmup gate and 30m keep-alive; increasing the request timeout alone is not the cold-start fix.

## Prompt Strategy

The prompt separates:

- `QUESTION`
- `EVIDENCE`
- `OUTPUT FORMAT`
- `RULES`

The model is told to answer only from evidence, avoid general knowledge, avoid unsupported inference, use only supplied chunk IDs, refuse when evidence is inadequate, and report unresolved conflicts.

## Citation Validation

The LLM may only return `citation_chunk_ids`.

The backend then:

- verifies every chunk ID exists in the supplied evidence
- rejects unknown chunk IDs
- removes duplicate citation IDs
- reconstructs filename, page numbers, and section path from `DocumentChunk`
- returns citations as structured data

The LLM is never trusted to provide citation metadata.

## Groundedness Strategy

This milestone uses a local deterministic check:

- cited evidence must exist
- answer must be non-empty
- all numbers in the answer must appear in cited evidence
- material answer tokens must overlap enough with cited evidence
- substantially overlapping statements must have compatible positive or negative polarity

The polarity check is a lightweight deterministic negation guard for common forms such as `not`, `no`, `never`, `cannot`, and contractions. It compares only substantially overlapping statements, so unrelated negated text does not automatically reject an answer. This remains intentionally simple and inspectable: it can catch obvious unsupported numeric and polarity claims, but it is not a complete natural-language entailment system.

## Refusal Strategy

The service refuses when:

- the question is empty
- evidence is missing
- citation IDs are hallucinated
- generated claims fail the grounding check
- the model itself returns `status="refused"`

Refusal is represented as structured output with `status="refused"`, no citations, and a machine-readable reason.

Model timeouts, unavailable inference, and unusable or malformed model responses instead raise `GenerationError`. The API maps these infrastructure failures to HTTP 503, and evaluation marks the run incomplete; they are not semantic refusals. See [model-service failures](MODEL_SERVICE_FAILURES.md).

## Conflict Handling

Two cases are handled:

- Explicit supersession: if evidence says a policy replaces or supersedes another, the service uses the superseding chunk.
- Unresolved contradiction: if scoped evidence contains conflicting policy values without precedence, the service returns `status="conflict"` and cites the conflicting chunks.

The service does not assume newer filenames, larger version numbers, timestamps, or newer dates win unless evidence establishes authority.

## Table Questions

Table evidence comes from `DocumentChunk.metadata["tables"]` and is included in `chunk_to_index_text`. The answer can cite the table chunk, and the backend preserves the original page and section metadata.

## Evaluation

Run deterministic synthetic generation evaluation:

```powershell
python scripts/evaluate_generation.py
```

Run optional local Ollama evaluation:

```powershell
python scripts/evaluate_generation.py --use-ollama
```

Run the smoke/integration summary:

```powershell
python scripts/test_local_generation.py
```

## Known Limitations

- The grounding check is lexical, numeric, and polarity-aware, not full semantic entailment.
- Refusal thresholds are not tuned for production.
- Conflict detection handles simple synthetic policy patterns.
- Ollama model output quality can vary.
- Cross-encoder relevance does not guarantee evidence supports the final answer.
- This historical milestone did not implement streaming or a frontend; the current API and frontend are documented separately above. There is no agent loop.
