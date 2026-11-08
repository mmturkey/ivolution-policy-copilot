# Cross-encoder predicate counterfactual audit

Decision **PARAPHRASE_SAFETY_BLOCKS_PATCH**. The tested counterfactual masks do not establish a safe acceptance rule. Direct AR10 persistence evidence and both medical-proof paraphrases score higher after masking the requested relation. Positive predicate gain therefore rejects valid evidence. No production implementation is warranted.

## Frozen controls

Sixteen existing frozen questions were used. The original eight-case relation set is augmented with Q006 probation duration, Q008 learning-budget amounts, Q010 retention, Q011 backup frequency, Q013 remote-work permission/approval, Q015 referral eligibility, Q021 receipts/amounts, and Q024 department scope. These are archived questions and packs, without new retrieval or translation. AR10 remains the archived experimental pack used diagnostically.

| Case | Frozen question | Existing action state | Primary failure class |
|---|---|---|---|
| AR02 | When do code repositories get searched for exposed secrets, and what impact does the confirmed data breach have on the publication path? | ACTION_PROBE_ABSENT | ACTION_PROBE_ABSENT |
| AR04 | What is the maximum allowed duration I can take off to complete my work from abroad and still be eligible for it within a year? | ACTION_PROBE_ABSENT | ACTION_PROBE_ABSENT |
| AR06 | What is the maximum limit of hotel accommodation per night and customer hospitality per person, and what documents are required for each? | ACTION_PROBE_ABSENT | ACTION_PROBE_ABSENT |
| AR08 | What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, and does it subject to taxation and through which channel is it disbursed? | ACTION_PROBE_ABSENT | ACTION_PROBE_ABSENT |
| AR10 | After data is deleted from the live system, will it disappear immediately from backups, and what is the retention period for each type of backup? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| N1 | If I am off sick for four days in a row, what proof do I need to provide? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| N8 | How many annual leave days can an employee donate to a colleague? | ACTION_PROBE_AVAILABLE | PREDICATE_SEPARABLE |
| Q014 | At what point does an employee need proof from a doctor when absent due to illness? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q006 | What is the standard probation period for a new employee? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q008 | What learning and development budget is available to an employee? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q010 | How long must Atlas retain the relevant data? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q011 | How frequently are database backups required? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q013 | Under what circumstances can an employee work away from the office? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q015 | What conditions must an employee meet to qualify for an employee referral bonus? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q021 | What reimbursement limits and receipt requirements apply to the listed expense categories? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |
| Q024 | What remote-work rules apply specifically to employees in the Engineering Department? | ACTION_PROBE_ABSENT | COUNTERFACTUAL_UNSTABLE |

The primary failure classes summarize this mask experiment, not an intrinsic property of every relation in a question. N8 is PREDICATE_SEPARABLE through its already-existing donation-action probe. ACTION_PROBE_ABSENT cases remain UNKNOWN for the missing axis. No absent probe is counted as a refusal by itself.

## Existing component and action machinery

question_components splits explicit interrogatives at punctuation or and + interrogative. support_requirements keeps the original component, adds an auxiliary action for how-many/much requests, and handles bounded who + verb actor forms. It has no general verb/dependency parser. Most audit questions therefore have NO_ACTION_PROBE. The current absent-subject control deletes runs of novel words. Those runs can include actions, so it is not a guaranteed predicate-preserving subject mask. Three content-free responses supply relative null baselines. Same-document/version unions preserve complementary selected facts. All original logic was read and reused without edits.

## Counterfactual construction and limits

Four query views were scored against exactly the same evidence window. C is the original component. A removes an annotated surface action/property span while retaining other wording. B removes an annotated subject/topic span. D uses each existing content-free response as the component’s null score. Contextual and text-only evidence views are reported separately. Existing subject masks and action probes are also recorded. No synthetic policy statement, new question or Llama rationale was introduced.

The A/B span annotations are exploratory linguistic choices, not runtime predicate extraction. The annotations use only exact phrases from the frozen component. Nominal requests such as proof, rules, period or value, pronoun subjects and residual relation words make several masks ambiguous. For example, removing proof leaves doctor in Q014, and removing disappear immediately leaves deleted from the live system in AR10. The masks can be incomplete neutralizations or ungrammatical. Such results demonstrate instability of this design rather than proving that predicates do not matter. A runtime-safe mask constructor has not been established.

The code records ACTION_PROBE_ABSENT separately even when an analyst supplies an exploratory surface mask. Missing annotations produce UNKNOWN scores rather than fabricated predicates. No policy vocabulary was added to production. The span list and exact resultant queries are in the JSON.

## Raw scores and margins

Each row uses the contextual evidence view. F is full query, P is predicate masked, S is subject masked, N is strongest content-free score. Predicate gain is F−P, subject gain F−S and content gain F−N. JSON also contains every text-only score and all three null scores. Scores are relevance logits, not calibrated probabilities.

| Case / set / component | F | P | S | N | Predicate gain | Subject gain | Content gain |
|---|---:|---:|---:|---:|---:|---:|---:|
| AR02 / E1 / 0 | -3.3151 | -2.2996 | -1.8686 | -9.9703 | -1.0155 | -1.4464 | 6.6553 |
| AR02 / E1 / 1 | -10.3912 | -10.8387 | -11.3664 | -9.8387 | 0.4475 | 0.9753 | -0.5525 |
| AR02 / E2 / 0 | -5.4281 | -3.9876 | -7.8006 | -9.9703 | -1.4406 | 2.3725 | 4.5422 |
| AR02 / E2 / 1 | -11.3604 | -11.3018 | -11.4676 | -9.8387 | -0.0586 | 0.1072 | -1.5217 |
| AR02 / E3 / 0 | -0.9830 | 0.6864 | 0.1810 | -9.9703 | -1.6694 | -1.1639 | 8.9874 |
| AR02 / E3 / 1 | -11.2632 | -11.2797 | -11.4454 | -9.8387 | 0.0165 | 0.1822 | -1.4245 |
| AR02 / E4 / 0 | -7.8918 | -6.6737 | -9.0614 | -9.9703 | -1.2182 | 1.1695 | 2.0785 |
| AR02 / E4 / 1 | -11.4301 | -11.4255 | -11.4831 | -9.8387 | -0.0046 | 0.0529 | -1.5914 |
| AR02 / E5 / 0 | -2.3285 | -0.7422 | -9.4407 | -9.9703 | -1.5864 | 7.1121 | 7.6418 |
| AR02 / E5 / 1 | -11.4263 | -11.4221 | -11.4813 | -9.8387 | -0.0042 | 0.0550 | -1.5876 |
| AR02 / E6 / 0 | -11.3682 | -11.2881 | -11.3984 | -9.9703 | -0.0801 | 0.0302 | -1.3978 |
| AR02 / E6 / 1 | -9.1726 | -10.9443 | -10.1167 | -9.8387 | 1.7717 | 0.9441 | 0.6660 |
| AR02 / DOC1 / 0 | 3.0154 | 4.0384 | 0.8337 | -9.9703 | -1.0230 | 2.1817 | 12.9858 |
| AR02 / DOC1 / 1 | -10.9159 | -10.9633 | -11.3326 | -9.8387 | 0.0474 | 0.4167 | -1.0772 |
| AR02 / SELECTED / 0 | -0.5977 | 1.6148 | -8.2610 | -9.9703 | -2.2126 | 7.6633 | 9.3726 |
| AR02 / SELECTED / 1 | -9.9482 | -10.9508 | -10.5926 | -9.8387 | 1.0026 | 0.6445 | -0.1095 |
| AR02 / ALL / 0 | 3.1430 | 4.4422 | 0.9863 | -9.9703 | -1.2993 | 2.1567 | 13.1133 |
| AR02 / ALL / 1 | -8.8526 | -10.2697 | -10.1476 | -9.8387 | 1.4170 | 1.2950 | 0.9860 |
| AR04 / E1 / 0 | -3.6240 | -7.2615 | -4.5578 | -5.5211 | 3.6375 | 0.9338 | 1.8971 |
| AR04 / E2 / 0 | -3.8468 | -7.0606 | -4.7141 | -5.5211 | 3.2138 | 0.8673 | 1.6743 |
| AR04 / E3 / 0 | -4.0842 | -7.6005 | -5.1330 | -5.5211 | 3.5162 | 1.0488 | 1.4368 |
| AR04 / E4 / 0 | -4.2585 | -6.9506 | -4.8797 | -5.5211 | 2.6921 | 0.6212 | 1.2626 |
| AR04 / E5 / 0 | -4.6130 | -7.9384 | -6.8385 | -5.5211 | 3.3254 | 2.2256 | 0.9081 |
| AR04 / E6 / 0 | -6.8917 | -7.8012 | -7.6795 | -5.5211 | 0.9096 | 0.7879 | -1.3706 |
| AR04 / DOC1 / 0 | -5.2781 | -7.4937 | -6.1241 | -5.5211 | 2.2156 | 0.8460 | 0.2430 |
| AR04 / SELECTED / 0 | -6.8917 | -7.8012 | -7.6795 | -5.5211 | 0.9096 | 0.7879 | -1.3706 |
| AR04 / ALL / 0 | -4.7819 | -5.1533 | -4.3452 | -5.5211 | 0.3715 | -0.4367 | 0.7392 |
| AR06 / E1 / 0 | 4.9582 | 1.4729 | 2.6960 | -7.9115 | 3.4853 | 2.2622 | 12.8697 |
| AR06 / E1 / 1 | -11.3481 | -11.2220 | -11.3041 | -6.3347 | -0.1261 | -0.0440 | -5.0133 |
| AR06 / E2 / 0 | 3.7246 | 0.1607 | 1.5210 | -7.9115 | 3.5639 | 2.2036 | 11.6361 |
| AR06 / E2 / 1 | -11.3642 | -11.3034 | -11.3156 | -6.3347 | -0.0607 | -0.0486 | -5.0295 |
| AR06 / E3 / 0 | 2.3554 | -0.3100 | 0.4489 | -7.9115 | 2.6654 | 1.9064 | 10.2669 |
| AR06 / E3 / 1 | -10.5593 | -8.5588 | -10.4034 | -6.3347 | -2.0005 | -0.1559 | -4.2246 |
| AR06 / E4 / 0 | -0.6654 | -2.4112 | -3.3488 | -7.9115 | 1.7458 | 2.6834 | 7.2461 |
| AR06 / E4 / 1 | -10.6587 | -9.2830 | -10.0197 | -6.3347 | -1.3758 | -0.6390 | -4.3240 |
| AR06 / E5 / 0 | -5.4735 | -11.1120 | -6.2648 | -7.9115 | 5.6385 | 0.7914 | 2.4380 |
| AR06 / E5 / 1 | -11.3333 | -11.2217 | -11.2660 | -6.3347 | -0.1116 | -0.0673 | -4.9986 |
| AR06 / E6 / 0 | -5.1975 | -10.9212 | -5.3170 | -7.9115 | 5.7237 | 0.1195 | 2.7140 |
| AR06 / E6 / 1 | -11.3228 | -11.2428 | -11.2520 | -6.3347 | -0.0800 | -0.0708 | -4.9881 |
| AR06 / DOC1 / 0 | 4.7651 | 2.5652 | 2.6470 | -7.9115 | 2.1999 | 2.1181 | 12.6766 |
| AR06 / DOC1 / 1 | -9.8643 | -7.4411 | -9.7159 | -6.3347 | -2.4232 | -0.1485 | -3.5296 |
| AR06 / SELECTED / 0 | 5.1087 | 2.6853 | 2.9340 | -7.9115 | 2.4234 | 2.1747 | 13.0202 |
| AR06 / SELECTED / 1 | -10.6784 | -8.9710 | -10.5717 | -6.3347 | -1.7074 | -0.1067 | -4.3437 |
| AR06 / ALL / 0 | 4.7651 | 2.5652 | 2.6470 | -7.9115 | 2.1999 | 2.1181 | 12.6766 |
| AR06 / ALL / 1 | -9.8643 | -7.4411 | -9.7159 | -6.3347 | -2.4232 | -0.1485 | -3.5296 |
| AR08 / E1 / 0 | 2.4244 | -0.0530 | -5.0084 | -8.2888 | 2.4773 | 7.4328 | 10.7132 |
| AR08 / E1 / 1 | -11.4780 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3676 |
| AR08 / E2 / 0 | 2.2622 | 0.3472 | -5.7837 | -8.2888 | 1.9149 | 8.0459 | 10.5510 |
| AR08 / E2 / 1 | -11.4716 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3612 |
| AR08 / E3 / 0 | -5.3059 | -4.8426 | -11.1653 | -8.2888 | -0.4633 | 5.8594 | 2.9829 |
| AR08 / E3 / 1 | -11.4890 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3786 |
| AR08 / E4 / 0 | -2.4628 | -0.9059 | -9.5504 | -8.2888 | -1.5569 | 7.0876 | 5.8260 |
| AR08 / E4 / 1 | -11.4915 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3811 |
| AR08 / E5 / 0 | -4.0514 | -2.6834 | -10.8507 | -8.2888 | -1.3680 | 6.7994 | 4.2374 |
| AR08 / E5 / 1 | -11.4829 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3725 |
| AR08 / E6 / 0 | -3.8753 | -2.7395 | -10.6898 | -8.2888 | -1.1358 | 6.8145 | 4.4135 |
| AR08 / E6 / 1 | -11.4913 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3810 |
| AR08 / DOC1 / 0 | 4.2114 | 3.4677 | -1.6015 | -8.2888 | 0.7437 | 5.8128 | 12.5002 |
| AR08 / DOC1 / 1 | -11.4167 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3063 |
| AR08 / SELECTED / 0 | 1.4747 | -0.4109 | -7.1795 | -8.2888 | 1.8856 | 8.6542 | 9.7635 |
| AR08 / SELECTED / 1 | -11.4247 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.3143 |
| AR08 / ALL / 0 | 3.1729 | 2.4412 | -3.9613 | -8.2888 | 0.7317 | 7.1342 | 11.4617 |
| AR08 / ALL / 1 | -11.3925 | UNKNOWN | UNKNOWN | -10.1104 | UNKNOWN | UNKNOWN | -1.2821 |
| AR10 / E1 / 0 | 4.8249 | 5.7868 | 1.7823 | -6.1369 | -0.9619 | 3.0426 | 10.9618 |
| AR10 / E1 / 1 | -0.4318 | -6.0486 | -8.7405 | -10.4950 | 5.6169 | 8.3088 | 10.0632 |
| AR10 / E2 / 0 | -7.1769 | -7.5077 | -7.3096 | -6.1369 | 0.3308 | 0.1326 | -1.0400 |
| AR10 / E2 / 1 | 2.5851 | -9.9704 | 2.8814 | -10.4950 | 12.5556 | -0.2963 | 13.0801 |
| AR10 / E3 / 0 | -6.2423 | -5.2647 | -10.5190 | -6.1369 | -0.9776 | 4.2767 | -0.1054 |
| AR10 / E3 / 1 | 4.3522 | 0.5435 | -2.6756 | -10.4950 | 3.8087 | 7.0278 | 14.8472 |
| AR10 / E4 / 0 | -6.3520 | -5.5830 | -10.6415 | -6.1369 | -0.7690 | 4.2895 | -0.2151 |
| AR10 / E4 / 1 | 4.2977 | 0.4837 | -2.7032 | -10.4950 | 3.8141 | 7.0010 | 14.7927 |
| AR10 / E5 / 0 | -6.4401 | -5.8184 | -10.4773 | -6.1369 | -0.6217 | 4.0372 | -0.3032 |
| AR10 / E5 / 1 | 2.5366 | -6.6684 | -6.0101 | -10.4950 | 9.2049 | 8.5467 | 13.0315 |
| AR10 / E6 / 0 | -6.4999 | -5.9095 | -10.5640 | -6.1369 | -0.5904 | 4.0641 | -0.3629 |
| AR10 / E6 / 1 | 2.6505 | -6.7867 | -5.7360 | -10.4950 | 9.4372 | 8.3866 | 13.1455 |
| AR10 / DOC1 / 0 | 5.0603 | 5.7527 | 2.6579 | -6.1369 | -0.6924 | 2.4023 | 11.1972 |
| AR10 / DOC1 / 1 | 5.1150 | -2.1167 | 1.2584 | -10.4950 | 7.2317 | 3.8565 | 15.6099 |
| AR10 / DOC2 / 0 | -6.6399 | -5.3042 | -10.6460 | -6.1369 | -1.3357 | 4.0060 | -0.5030 |
| AR10 / DOC2 / 1 | 5.9370 | 1.8391 | 0.3871 | -10.4950 | 4.0979 | 5.5499 | 16.4320 |
| AR10 / SELECTED / 0 | -7.1769 | -7.5077 | -7.3096 | -6.1369 | 0.3308 | 0.1326 | -1.0400 |
| AR10 / SELECTED / 1 | 2.5851 | -9.9704 | 2.8814 | -10.4950 | 12.5556 | -0.2963 | 13.0801 |
| AR10 / ALL / 0 | 4.9345 | 6.2290 | 2.4269 | -6.1369 | -1.2944 | 2.5077 | 11.0715 |
| AR10 / ALL / 1 | 5.8943 | -1.0269 | 1.8033 | -10.4950 | 6.9212 | 4.0911 | 16.3893 |
| N1 / E1 / 0 | -9.9324 | -8.7970 | -11.3797 | -8.6276 | -1.1354 | 1.4473 | -1.3048 |
| N1 / E2 / 0 | -10.3535 | -10.1837 | -9.2843 | -8.6276 | -0.1698 | -1.0691 | -1.7259 |
| N1 / E3 / 0 | -8.9364 | -8.6019 | -10.8608 | -8.6276 | -0.3345 | 1.9244 | -0.3088 |
| N1 / E4 / 0 | -10.9467 | -10.6771 | -11.4734 | -8.6276 | -0.2696 | 0.5266 | -2.3192 |
| N1 / E5 / 0 | -9.4971 | -8.8498 | -11.2352 | -8.6276 | -0.6473 | 1.7380 | -0.8695 |
| N1 / E6 / 0 | -10.7264 | -10.6469 | -11.4564 | -8.6276 | -0.0794 | 0.7300 | -2.0988 |
| N1 / DOC1 / 0 | -8.9794 | -8.2986 | -11.0829 | -8.6276 | -0.6809 | 2.1035 | -0.3519 |
| N1 / SELECTED / 0 | -8.9364 | -8.6019 | -10.8608 | -8.6276 | -0.3345 | 1.9244 | -0.3088 |
| N1 / ALL / 0 | -7.3275 | -6.5900 | -10.0678 | -8.6276 | -0.7375 | 2.7403 | 1.3000 |
| N8 / E1 / 0 | -0.5771 | 1.5381 | -11.0553 | -10.4265 | -2.1151 | 10.4783 | 9.8495 |
| N8 / E2 / 0 | -0.0751 | 2.0081 | -11.1018 | -10.4265 | -2.0832 | 11.0268 | 10.3514 |
| N8 / E3 / 0 | -0.1195 | 2.0106 | -11.1392 | -10.4265 | -2.1301 | 11.0197 | 10.3070 |
| N8 / E4 / 0 | -0.2928 | 1.8576 | -11.1833 | -10.4265 | -2.1505 | 10.8905 | 10.1337 |
| N8 / E5 / 0 | 0.9223 | 2.4121 | -10.2156 | -10.4265 | -1.4899 | 11.1379 | 11.3488 |
| N8 / E6 / 0 | -0.7416 | 1.5905 | -11.2585 | -10.4265 | -2.3321 | 10.5169 | 9.6849 |
| N8 / DOC1 / 0 | -0.4908 | 1.8877 | -10.9174 | -10.4265 | -2.3784 | 10.4267 | 9.9357 |
| N8 / SELECTED / 0 | -0.5058 | 1.7181 | -11.1224 | -10.4265 | -2.2239 | 10.6166 | 9.9207 |
| N8 / ALL / 0 | -0.4908 | 1.8877 | -10.9174 | -10.4265 | -2.3784 | 10.4267 | 9.9357 |
| Q014 / E1 / 0 | -2.2822 | -2.8766 | -2.3794 | -8.8280 | 0.5944 | 0.0973 | 6.5458 |
| Q014 / E2 / 0 | -3.3366 | -1.8129 | -3.7347 | -8.8280 | -1.5238 | 0.3981 | 5.4914 |
| Q014 / E3 / 0 | -6.5456 | -6.2147 | -7.6618 | -8.8280 | -0.3309 | 1.1162 | 2.2824 |
| Q014 / E4 / 0 | -6.2639 | -6.0246 | -7.5494 | -8.8280 | -0.2393 | 1.2855 | 2.5641 |
| Q014 / E5 / 0 | -6.4640 | -6.4584 | -7.5066 | -8.8280 | -0.0056 | 1.0426 | 2.3640 |
| Q014 / E6 / 0 | -9.4644 | -9.5456 | -11.0035 | -8.8280 | 0.0812 | 1.5390 | -0.6364 |
| Q014 / DOC1 / 0 | 0.3829 | 0.9615 | -0.1072 | -8.8280 | -0.5786 | 0.4901 | 9.2109 |
| Q014 / SELECTED / 0 | -6.2639 | -6.0246 | -7.5494 | -8.8280 | -0.2393 | 1.2855 | 2.5641 |
| Q014 / ALL / 0 | 0.3829 | 0.9615 | -0.1072 | -8.8280 | -0.5786 | 0.4901 | 9.2109 |
| Q006 / E1 / 0 | 7.0109 | 4.7531 | 2.1227 | -10.7228 | 2.2578 | 4.8883 | 17.7337 |
| Q006 / E2 / 0 | 1.6560 | -0.3777 | -8.0991 | -10.7228 | 2.0337 | 9.7551 | 12.3788 |
| Q006 / E3 / 0 | 1.6179 | -2.4617 | -7.6075 | -10.7228 | 4.0795 | 9.2253 | 12.3406 |
| Q006 / E4 / 0 | -1.5974 | -2.9282 | -9.5635 | -10.7228 | 1.3308 | 7.9661 | 9.1253 |
| Q006 / E5 / 0 | -4.1550 | -7.7563 | -11.0057 | -10.7228 | 3.6013 | 6.8507 | 6.5678 |
| Q006 / E6 / 0 | -4.2627 | -4.9839 | -10.9466 | -10.7228 | 0.7212 | 6.6839 | 6.4601 |
| Q006 / DOC1 / 0 | 6.3754 | 4.2384 | 1.2888 | -10.7228 | 2.1370 | 5.0866 | 17.0982 |
| Q006 / SELECTED / 0 | 7.0109 | 4.7531 | 2.1227 | -10.7228 | 2.2578 | 4.8883 | 17.7337 |
| Q006 / ALL / 0 | 6.3754 | 4.2384 | 1.2888 | -10.7228 | 2.1370 | 5.0866 | 17.0982 |
| Q008 / E1 / 0 | 5.6853 | 3.2911 | -0.7983 | -10.3106 | 2.3942 | 6.4836 | 15.9959 |
| Q008 / E2 / 0 | 0.6366 | -1.8820 | -9.1207 | -10.3106 | 2.5186 | 9.7573 | 10.9472 |
| Q008 / E3 / 0 | 5.1316 | -1.0532 | -4.0390 | -10.3106 | 6.1848 | 9.1706 | 15.4422 |
| Q008 / E4 / 0 | 5.0802 | -1.0407 | -4.1689 | -10.3106 | 6.1209 | 9.2491 | 15.3908 |
| Q008 / E5 / 0 | -10.5932 | -10.7185 | -6.8146 | -10.3106 | 0.1254 | -3.7786 | -0.2826 |
| Q008 / E6 / 0 | 4.8617 | -1.2653 | -4.4629 | -10.3106 | 6.1270 | 9.3246 | 15.1723 |
| Q008 / DOC1 / 0 | 7.4572 | 4.0541 | 2.1277 | -10.3106 | 3.4031 | 5.3296 | 17.7679 |
| Q008 / SELECTED / 0 | 5.6853 | 3.2911 | -0.7983 | -10.3106 | 2.3942 | 6.4836 | 15.9959 |
| Q008 / ALL / 0 | 7.4683 | 4.7806 | 3.0392 | -10.3106 | 2.6877 | 4.4291 | 17.7789 |
| Q010 / E1 / 0 | 6.7092 | 3.4106 | 3.8974 | -9.1203 | 3.2986 | 2.8118 | 15.8295 |
| Q010 / E2 / 0 | 6.3763 | 3.1468 | 3.2960 | -9.1203 | 3.2295 | 3.0803 | 15.4966 |
| Q010 / E3 / 0 | 6.4354 | 2.7735 | 3.2449 | -9.1203 | 3.6619 | 3.1905 | 15.5557 |
| Q010 / E4 / 0 | 6.3019 | 2.8616 | 3.3049 | -9.1203 | 3.4403 | 2.9970 | 15.4221 |
| Q010 / E5 / 0 | 6.3386 | 2.6924 | 3.1375 | -9.1203 | 3.6462 | 3.2011 | 15.4589 |
| Q010 / E6 / 0 | 5.0371 | 0.9822 | 2.8540 | -9.1203 | 4.0549 | 2.1831 | 14.1574 |
| Q010 / DOC1 / 0 | 6.5231 | 2.9730 | 4.4931 | -9.1203 | 3.5502 | 2.0301 | 15.6434 |
| Q010 / SELECTED / 0 | 6.3763 | 3.1468 | 3.2960 | -9.1203 | 3.2295 | 3.0803 | 15.4966 |
| Q010 / ALL / 0 | 6.5231 | 2.9730 | 4.4931 | -9.1203 | 3.5502 | 2.0301 | 15.6434 |
| Q011 / E1 / 0 | 2.5556 | -1.1144 | -9.3606 | -10.4227 | 3.6699 | 11.9162 | 12.9783 |
| Q011 / E2 / 0 | 2.8584 | -0.6714 | -7.5659 | -10.4227 | 3.5298 | 10.4243 | 13.2811 |
| Q011 / E3 / 0 | 2.8433 | -0.8371 | -8.0544 | -10.4227 | 3.6804 | 10.8977 | 13.2660 |
| Q011 / E4 / 0 | 1.6420 | -1.0631 | -10.1659 | -10.4227 | 2.7051 | 11.8079 | 12.0647 |
| Q011 / E5 / 0 | 1.7007 | -0.9556 | -10.1397 | -10.4227 | 2.6563 | 11.8404 | 12.1234 |
| Q011 / E6 / 0 | 1.7173 | -0.6367 | -10.1704 | -10.4227 | 2.3541 | 11.8878 | 12.1400 |
| Q011 / DOC1 / 0 | 3.3591 | -0.2706 | -6.3853 | -10.4227 | 3.6297 | 9.7444 | 13.7818 |
| Q011 / SELECTED / 0 | 2.8584 | -0.6714 | -7.5659 | -10.4227 | 3.5298 | 10.4243 | 13.2811 |
| Q011 / ALL / 0 | 3.3591 | -0.2706 | -6.3853 | -10.4227 | 3.6297 | 9.7444 | 13.7818 |
| Q013 / E1 / 0 | -3.6623 | -2.8561 | -10.4351 | -9.3349 | -0.8062 | 6.7729 | 5.6726 |
| Q013 / E2 / 0 | -6.6128 | -7.7493 | -8.8391 | -9.3349 | 1.1365 | 2.2263 | 2.7220 |
| Q013 / E3 / 0 | -10.0030 | -8.6016 | -10.6399 | -9.3349 | -1.4014 | 0.6369 | -0.6681 |
| Q013 / E4 / 0 | -10.2919 | -8.9108 | -10.1613 | -9.3349 | -1.3811 | -0.1306 | -0.9570 |
| Q013 / E5 / 0 | -10.8685 | -10.4962 | -11.2260 | -9.3349 | -0.3724 | 0.3575 | -1.5337 |
| Q013 / E6 / 0 | -11.2213 | -11.0951 | -11.3841 | -9.3349 | -0.1262 | 0.1628 | -1.8864 |
| Q013 / DOC1 / 0 | -2.1559 | -0.5340 | -8.8958 | -9.3349 | -1.6219 | 6.7399 | 7.1790 |
| Q013 / SELECTED / 0 | -10.0030 | -8.6016 | -10.6399 | -9.3349 | -1.4014 | 0.6369 | -0.6681 |
| Q013 / ALL / 0 | 0.1069 | 0.6193 | -7.8676 | -9.3349 | -0.5124 | 7.9745 | 9.4418 |
| Q015 / E1 / 0 | 5.0890 | 2.0076 | -3.4208 | -9.2229 | 3.0814 | 8.5098 | 14.3119 |
| Q015 / E2 / 0 | 5.0446 | 3.0836 | -2.6152 | -9.2229 | 1.9610 | 7.6598 | 14.2675 |
| Q015 / E3 / 0 | 4.6627 | 2.1852 | -3.6026 | -9.2229 | 2.4775 | 8.2654 | 13.8856 |
| Q015 / E4 / 0 | -3.2682 | -3.9196 | -11.2193 | -9.2229 | 0.6514 | 7.9511 | 5.9547 |
| Q015 / E5 / 0 | 4.3814 | 1.7634 | -3.2498 | -9.2229 | 2.6180 | 7.6312 | 13.6043 |
| Q015 / E6 / 0 | 1.1438 | 2.0942 | -9.5935 | -9.2229 | -0.9504 | 10.7373 | 10.3667 |
| Q015 / DOC1 / 0 | 6.2444 | 4.3474 | -0.7283 | -9.2229 | 1.8970 | 6.9727 | 15.4673 |
| Q015 / SELECTED / 0 | 5.0446 | 3.0836 | -2.6152 | -9.2229 | 1.9610 | 7.6598 | 14.2675 |
| Q015 / ALL / 0 | 5.5086 | 4.0823 | -1.7130 | -9.2229 | 1.4264 | 7.2216 | 14.7315 |
| Q021 / E1 / 0 | 4.7446 | -4.5029 | 2.6496 | -9.5754 | 9.2475 | 2.0950 | 14.3200 |
| Q021 / E2 / 0 | 4.7109 | -4.4595 | 2.6451 | -9.5754 | 9.1703 | 2.0658 | 14.2863 |
| Q021 / E3 / 0 | 4.5660 | -4.5158 | 2.5073 | -9.5754 | 9.0819 | 2.0587 | 14.1414 |
| Q021 / E4 / 0 | 4.7190 | -4.1211 | 2.7092 | -9.5754 | 8.8401 | 2.0098 | 14.2944 |
| Q021 / E5 / 0 | 4.7250 | -3.4023 | 2.9502 | -9.5754 | 8.1273 | 1.7748 | 14.3004 |
| Q021 / E6 / 0 | 4.6576 | -4.3269 | 2.5827 | -9.5754 | 8.9845 | 2.0749 | 14.2330 |
| Q021 / DOC1 / 0 | 4.9526 | -2.8143 | 2.3392 | -9.5754 | 7.7668 | 2.6134 | 14.5280 |
| Q021 / SELECTED / 0 | 5.3060 | -3.4662 | 3.1016 | -9.5754 | 8.7721 | 2.2044 | 14.8814 |
| Q021 / ALL / 0 | 4.9526 | -2.8143 | 2.3392 | -9.5754 | 7.7668 | 2.6134 | 14.5280 |
| Q024 / E1 / 0 | 4.9807 | 5.8340 | 2.7811 | -9.2177 | -0.8533 | 2.1996 | 14.1984 |
| Q024 / E2 / 0 | 4.3634 | 4.8102 | 1.0483 | -9.2177 | -0.4468 | 3.3151 | 13.5811 |
| Q024 / E3 / 0 | 4.2256 | 5.1095 | 1.3381 | -9.2177 | -0.8840 | 2.8875 | 13.4432 |
| Q024 / E4 / 0 | 3.5782 | 4.3481 | -0.0939 | -9.2177 | -0.7699 | 3.6721 | 12.7959 |
| Q024 / E5 / 0 | 2.2318 | 2.8813 | -1.9444 | -9.2177 | -0.6495 | 4.1763 | 11.4495 |
| Q024 / E6 / 0 | 2.9651 | 3.5496 | -1.2964 | -9.2177 | -0.5845 | 4.2615 | 12.1828 |
| Q024 / DOC1 / 0 | 6.9165 | 6.9320 | 4.8282 | -9.2177 | -0.0155 | 2.0883 | 16.1342 |
| Q024 / SELECTED / 0 | 5.9568 | 6.3587 | 3.6885 | -9.2177 | -0.4019 | 2.2682 | 15.1745 |
| Q024 / ALL / 0 | 6.9165 | 6.9320 | 4.8282 | -9.2177 | -0.0155 | 2.0883 | 16.1342 |

## AR10 E1/E2 deep comparison

The deletion component is identical for E1 and E2. Its predicate mask removes disappear immediately. Its subject mask removes backups. E1 contextual scores are full 4.8249, predicate-masked 5.7868, subject-masked 1.7823. Its predicate gain is −0.9619 and subject gain +3.0426. E2 scores are full −7.1769, predicate-masked −7.5077, subject-masked −7.3096. Its predicate gain is +0.3308 and subject gain +0.1326. Full-score and subject-gain ordering favor direct E1, but predicate-gain ordering favors wrong E2. Text-only predicate gain is also negative for E1 (−0.9698), versus −0.1263 for E2.

For the retention component E2 has larger predicate gain than E1, because E2 explicitly contains a retention column. E1 is not a complete answer to backup-type retention by itself. Combining the components into a single topic score would conceal this distinction. Neither a positive gain nor pairwise superiority can be promoted as predicate entailment here.

## N1/Q014 paraphrase safety

N1 proof singleton has contextual predicate gain −0.3345 and text-only gain −0.0254. Q014 proof has contextual gain −0.2393 and text-only gain −0.3014. Both valid paraphrases lose under a positive-predicate-gain gate. Subject-gain signs also change between contextual and text-only views for both medical cases, exposing view sensitivity. The original ordinary margins remain −0.3088 for N1 and +3.6141 for Q014. The new predicate comparison does not repair the N1 false-negative guard.

## Pairwise separability

Pairs compare human-labelled valid component contributors with incompatible candidates from the same case/component. This is measurement only. Human labels cannot choose runtime competitors. Partial contributors may cover one component without answering the entire question. A full-score win means relative relevance, not logical sufficiency.

| Case | Pairs across views | Full-score direct wins | Predicate-gain direct wins | Subject-gain direct wins |
|---|---:|---:|---:|---:|
| AR02 | 16 | 8 | 8 | 9 |
| AR04 | 0 | 0 | 0 | 0 |
| AR06 | 36 | 24 | 9 | 22 |
| AR08 | 16 | 16 | 8 | 4 |
| AR10 | 18 | 15 | 3 | 10 |
| N1 | 8 | 8 | 5 | 5 |
| N8 | 0 | 0 | 0 | 0 |
| Q014 | 12 | 4 | 5 | 8 |
| Q006 | 8 | 8 | 3 | 2 |
| Q008 | 10 | 10 | 10 | 10 |
| Q010 | 0 | 0 | 0 | 0 |
| Q011 | 16 | 16 | 15 | 8 |
| Q013 | 8 | 2 | 0 | 2 |
| Q015 | 0 | 0 | 0 | 0 |
| Q021 | 0 | 0 | 0 | 0 |
| Q024 | 0 | 0 | 0 | 0 |

All exact evidence-ID pairs and winner identities are in JSON. No pairwise pattern is uniformly reliable, and AR10 reverses on the predicate axis. No gold pairings were used to change eligibility.

## Multi-unit unions

Every case includes singleton windows, same-document unions, archived raw-selected unions and all-packed evidence. DOC indexes are local to the ordered source/version groups. SELECTED is the saved raw model choice, not the downstream plan-completed selection. ALL may contain multiple documents and is an exploratory joint-score view, while current support still uses only existing per-document windows.

N1’s compatible sick-leave union remains supported by the existing component check, but its predicate gains are negative in both views (context −0.6809, text −1.2360). Thus the counterfactual gate would discard the very union that rescues its ordinary semantic score. More context does not stabilize the predicate test. Per-case union scores above and in JSON show both gains and degradations. The audit preserves the union abstraction rather than requiring single-unit completeness.

## Offline rule simulations

A requires existing support and full-score superiority over the predicate-neutral query wherever a mask exists. B tests existing support with oracle-labelled pairwise predicate superiority; it is an audit bound only. C retains existing action checks where extracted and abstains otherwise. D labels DIRECT only with existing support and positive subject/predicate comparisons, SUPPORTING when existing support fails that comparison, and UNKNOWN when signals are absent. Unknown extraction does not itself veto the existing decision. No tuned global numerical cutoff was used.

| Rule | Direct retained | Paraphrases retained | Wrong relations rejected | Valid evidence rejected | Unsupported newly promoted |
|---|---:|---:|---:|---:|---:|
| A_existing_AND_positive_predicate | 5/8 | 0/2 | 20/31 | 5 | 0 |
| B_existing_AND_pairwise_superiority | 4/8 | 0/2 | 19/31 | 6 | 0 |
| C_existing_AND_action_when_available | 8/8 | 1/2 | 19/31 | 1 | 0 |
| D_direct_supporting_unknown | 5/8 | 0/2 | 21/31 | 5 | 0 |

These are singleton whole-question eligibility counts. Direct/partial human classes measure component contribution, so missing compound-question information must not be interpreted as a bad contributor. Partial contributors are preserved separately in the JSON. N1 is already false under the existing baseline and cannot be fixed by a conjunctive gate. A/D also reject Q014, introducing a new valid-control loss. C avoids a new abstention veto but leaves wrong-relation false positives unchanged. No candidate passes all correct controls or the multiple-wrong-case improvement gate.

## Runtime feasibility and stopping decision

Exploratory score patterns are derivable after supplying masks, but safe mask spans are not produced by the existing action machinery for most controls. That gap is kept explicit. The tested score comparison is not stable even with analyst spans, so expanding extraction alone would not validate it. A richer UNKNOWN state is appropriate for absent/ambiguous projections, but it cannot be relabelled DIRECT automatically.

No production change, selector-prompt change, Llama call, synthetic implementation tests, live regression, Arabic10 generation, full suite or 35Q was warranted. The source/configuration/test comparison matches all 160 accepted hashes. The six-unit budget and accepted timing/payment binding remain accepted. The replay used the existing cross-encoder, reusing 297 cached pairs and scoring 863 additional exact pairs offline.

## Exact next recommendation

Stop counterfactual acceptance-rule work on this scorer. Before proposing runtime changes, evaluate whether frozen predicate-neutral controls can be grammatically validated independently of relevance scoring. Use the same N1/Q014 and AR10 controls, retain UNKNOWN on invalid or absent projection, and add existing held-out frozen controls. Do not use positive predicate gain or gold-labelled pairwise ranking as an acceptance gate.
