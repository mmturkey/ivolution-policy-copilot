# Retrieval Module

This stage consumes `DocumentChunk` objects from ingestion. It does not read PDFs, call LLMs, generate answers, expose APIs, or validate citations.

## Architecture

```text
DocumentChunk records
  -> table-aware index text
  -> BM25 lexical index
  -> local dense embedding index
  -> Reciprocal Rank Fusion
  -> local cross-encoder reranking
  -> RetrievalResult candidates with original chunk metadata
  -> synthetic retrieval evaluation
```

## Dependencies

- `rank-bm25`: local lexical retrieval.
- `sentence-transformers`: local embedding model loading and inference.
- `faiss-cpu`: local vector search. If FAISS cannot be imported in another environment, the dense retriever falls back to a NumPy inner-product index.
- `cross-encoder/ms-marco-MiniLM-L-6-v2`: lightweight local reranking model loaded through Sentence Transformers.

No document text, chunks, embeddings, or indexes are uploaded. Public model weights may be downloaded by `sentence-transformers` when they are not already cached locally.

## Functions And Responsibilities

- `chunk_to_index_text(chunk)`: combines section headings, chunk text, and structured table records so table rows remain connected to their headers during retrieval.
- `BM25Retriever(chunks)`: tokenizes chunk index text and builds an in-memory BM25 index.
- `BM25Retriever.search(query, top_k=5)`: returns ranked `RetrievalResult` records with chunk IDs, scores, and original chunk metadata.
- `DenseRetriever(chunks)`: embeds table-aware chunk text locally and builds a FAISS vector index when available.
- `DenseRetriever.search(query, top_k=5)`: embeds the query locally and returns ranked `RetrievalResult` records.
- `reciprocal_rank_fusion(ranked_lists)`: combines ranked candidate lists using rank positions only, deduplicates by chunk ID, and preserves chunk metadata.
- `ReciprocalRankFusionRetriever`: queries BM25 and dense retrievers to a configurable depth, then returns fused candidates.
- `CrossEncoderReranker`: scores query-chunk text pairs locally and reranks candidates. Scores are ranking scores, not calibrated probabilities.
- `RerankingRetriever`: retrieves fused candidates, reranks them with the cross-encoder, and returns the final top K.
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
- RRF can promote the wrong item when both retrievers share the same confusion.
- Cross-encoder reranking is slower and its scores are not probabilities.
- There is no generation, API, agents, or frontend in this stage.

## Synthetic Evaluation Snapshot

Measured with 9 synthetic chunks and 9 synthetic questions on this Windows/Python 3.13 environment:

| Retriever | Answerable questions | Hit@1 | Hit@3 | Hit@5 | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| BM25 | 8 | 0.625 | 1.00 | 1.00 | Missed one policy-version case, one motor spec case, and one semantic spill-response case at rank 1. |
| Dense `sentence-transformers/all-MiniLM-L6-v2` | 8 | 0.75 | 1.00 | 1.00 | Used FAISS locally; confused 2025 travel with 2024 travel at rank 1. |
| BM25 + dense + RRF | 8 | 0.75 | 1.00 | 1.00 | Fixed BM25's 2024 travel and motor voltage misses, but retained leave carryover and 2025 travel confusion. |
| BM25 + dense + RRF + cross-encoder | 8 | 1.00 | 1.00 | 1.00 | Improved all answerable synthetic questions at rank 1, with much higher latency. |

The unavailable dental question is reported separately and does not count toward Hit@K.
