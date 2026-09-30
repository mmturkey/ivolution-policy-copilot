# Retrieval Module

This stage consumes `DocumentChunk` objects from ingestion. It does not read PDFs, call LLMs, generate answers, expose APIs, or validate citations.

## Architecture

```text
DocumentChunk records
  -> table-aware index text
  -> BM25 lexical index
  -> local dense embedding index
  -> RetrievalResult candidates with original chunk metadata
  -> synthetic retrieval evaluation
```

## Dependencies

- `rank-bm25`: local lexical retrieval.
- `sentence-transformers`: local embedding model loading and inference.
- `faiss-cpu`: local vector search. If FAISS cannot be imported in another environment, the dense retriever falls back to a NumPy inner-product index.

No document text, chunks, embeddings, or indexes are uploaded. Public model weights may be downloaded by `sentence-transformers` when they are not already cached locally.

## Functions And Responsibilities

- `chunk_to_index_text(chunk)`: combines section headings, chunk text, and structured table records so table rows remain connected to their headers during retrieval.
- `BM25Retriever(chunks)`: tokenizes chunk index text and builds an in-memory BM25 index.
- `BM25Retriever.search(query, top_k=5)`: returns ranked `RetrievalResult` records with chunk IDs, scores, and original chunk metadata.
- `DenseRetriever(chunks)`: embeds table-aware chunk text locally and builds a FAISS vector index when available.
- `DenseRetriever.search(query, top_k=5)`: embeds the query locally and returns ranked `RetrievalResult` records.
- `evaluate_retriever(name, retriever, questions)`: calculates Hit@K for answerable synthetic questions and reports unanswerable questions separately.

## Run Synthetic Evaluation

```powershell
python scripts/evaluate_retrieval.py
```

To avoid loading the dense model:

```powershell
python scripts/evaluate_retrieval.py --skip-dense
```

## Current Limitations

- Retrieval candidates are not answers.
- Hit@K does not prove groundedness, refusal quality, or citation correctness.
- BM25 is sensitive to wording and synonyms.
- Dense retrieval quality depends on the selected local embedding model.
- There is no hybrid retrieval, reranking, generation, API, or frontend in this stage.

## Synthetic Evaluation Snapshot

Measured with 7 synthetic chunks and 5 synthetic questions on this Windows/Python 3.13 environment:

| Retriever | Answerable questions | Hit@1 | Hit@3 | Hit@5 | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| BM25 | 4 | 0.75 | 1.00 | 1.00 | Missed the 2024 travel policy at rank 1 because another 2024 policy shared stronger terms. |
| Dense `sentence-transformers/all-MiniLM-L6-v2` | 4 | 0.75 | 1.00 | 1.00 | Used FAISS locally; ranked the 2024 carryover policy above the 2025 carryover policy for one paraphrase. |

The unavailable dental question is reported separately and does not count toward Hit@K.
