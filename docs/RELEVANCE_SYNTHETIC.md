# Synthetic Question Relevance

Local cross-encoder/ms-marco-MiniLM-L-6-v2; no Ollama or private data.

Cases: 29; positive: 16; negative: 13.

| Guard | Precision | Recall | False positives | False negatives |
| --- | ---: | ---: | ---: | ---: |
| A_lexical | 57.14% | 75.00% | 9 | 4 |
| B_lead_rank | 100.00% | 81.25% | 0 | 3 |
| C_veto_only | 72.73% | 100.00% | 6 | 0 |

These are development-set measurements, not independent calibration or private accuracy.
A/B are frozen historical baselines; only C is the production post-selection guard.
C neither scores nor requires rank, lexical question overlap, or an abstention comparison.
No veto found is not proof of relevance. Unrelated/wrong-rule selections without concrete conflicts can pass C.
Question splitting and explicit mismatch detection are bounded heuristics.

## Misclassification Counts

- A_lexical: 13 cases.
- B_lead_rank: 3 cases.
- C_veto_only: 6 cases.

Individual benchmark identifiers are omitted from this public summary. These are
historical experiment counts, not a new evaluation of the current guard.
