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

## Misclassifications

- A_lexical: SYN-REL-02, SYN-REL-03, SYN-REL-04, SYN-REL-13, SYN-REL-14, SYN-REL-15, SYN-REL-16, SYN-REL-17, SYN-REL-18, SYN-REL-19, SYN-REL-23, SYN-REL-24, SYN-REL-29
- B_lead_rank: SYN-REL-27, SYN-REL-28, SYN-REL-29
- C_veto_only: SYN-REL-13, SYN-REL-14, SYN-REL-20, SYN-REL-21, SYN-REL-23, SYN-REL-24
