# Local Ragas Evaluation

Ragas is an offline evaluation layer in this project. It is never called by ingestion, retrieval, grounded generation, or a runtime query path.

## Metric Boundaries

Retrieval remains responsible for:

- Hit@1, Hit@3, and Hit@5
- Ragas Context Precision: whether useful contexts rank ahead of irrelevant contexts
- Ragas Context Recall: whether retrieved contexts contain the claims needed by a synthetic reference answer

Generation remains responsible for:

- Ragas Faithfulness: whether response claims can be inferred from retrieved contexts
- deterministic citation validity and grounding checks
- refusal correctness
- conflict correctness
- table-answer correctness

The metrics are not combined into one accuracy score. Ragas complements rather than replaces application-specific checks.

## Local-Only Configuration

The evaluator configuration is explicit:

```text
provider=Ollama
base_url=http://localhost:11434
model=llama3:8b-instruct-q4_K_M
```

Non-loopback evaluator URLs are rejected. Before importing Ragas, the adapter sets `RAGAS_DO_NOT_TRACK=true` and disables LangChain/LangSmith tracing. No hosted inference provider is configured.

Ragas 0.4.3 currently imports a Vertex AI compatibility module removed from newer `langchain-community` releases. Development dependencies therefore pin `langchain-community==0.3.31` so the installed Ragas package imports correctly. This does not configure or invoke Vertex AI.

## Evaluation Records

The optional script uses only synthetic chunks and manually authored reference answers. Retrieved contexts come from the existing BM25, dense, RRF, and cross-encoder pipeline.

Answered records are converted to Ragas samples with:

- `user_input`: synthetic question
- `response`: synthetic application response
- `retrieved_contexts`: ranked chunk text from `RetrievalResult`
- `reference`: manually authored synthetic reference answer

Refusal cases have no supported answer. Unresolved conflicts have no single authoritative reference answer. Both remain in the report but are intentionally excluded from Faithfulness, Context Precision, and Context Recall.

## Running

Start Ollama locally and make sure the existing evaluator model is available. The script does not pull models.

```powershell
python scripts/evaluate_ragas.py
```

The script prints its safe local configuration before model or metric setup, then reports averages, per-question scores, exclusions, evaluator errors, deterministic-versus-Ragas disagreements, and average latency. It never prints contexts or document content.

The evaluator uses a 300-second per-metric timeout because Faithfulness and ranked Context Precision require multiple generations and can be slow when the 8B model runs primarily on CPU.

## Limitations

- Ragas scores depend on evaluator prompt interpretation and local model behavior.
- Small local models may produce malformed structured outputs or inconsistent judgments.
- Faithfulness is complementary to deterministic grounding and citation validation, not a replacement.
- Context Precision and Context Recall rely on manually authored synthetic references.
- A score of 1.0 is not proof that an answer is correct, safe, or complete.
- Refusals and unresolved conflicts require dedicated deterministic evaluation.
