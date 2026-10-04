# Synthetic Cross-Encoder Support Experiment

Model: `cross-encoder/ms-marco-MiniLM-L-6-v2`. Raw relevance scores, not entailment or probabilities.

60 fixed synthetic pairs: calibration 40 (16 positive, 24 negative); validation 20 (8 positive, 12 negative).
Domains differ across splits. Labels and splits were authored before model inference.
Criterion fixed before scoring: zero false positives, recall >= 0.80, and additional true positives
over guarded lexical on both splits. Threshold selection uses calibration only.

## Score Distribution

Original whole-pair scores before normalization/splitting:

| Split | Label | Count | Min | P25 | Median | P75 | Max |
|---|---|---:|---:|---:|---:|---:|---:|
| calibration | positive | 16 | 0.9752 | 6.7674 | 8.3280 | 9.0413 | 9.5983 |
| calibration | negative | 24 | -11.1958 | 5.3566 | 6.5349 | 8.4923 | 9.8313 |
| validation | positive | 8 | -1.1478 | 5.9035 | 6.9389 | 7.9036 | 9.1578 |
| validation | negative | 12 | -11.0533 | 5.5618 | 8.0280 | 8.7725 | 9.6493 |

Normalized statement-pair scores actually used by the support experiment:
each claim is scored separately, so compound examples can contribute multiple pairs.

| Split | Label | Count | Min | P25 | Median | P75 | Max |
|---|---|---:|---:|---:|---:|---:|---:|
| calibration | positive | 16 | -0.4447 | 6.5227 | 8.3992 | 9.1944 | 9.8042 |
| calibration | negative | 28 | -11.3448 | 4.1504 | 6.3718 | 7.7377 | 9.8876 |
| validation | positive | 8 | -2.3103 | 5.0642 | 7.0113 | 8.1218 | 9.5684 |
| validation | negative | 12 | -11.1478 | 5.4321 | 8.1570 | 8.9351 | 9.8007 |

## Measured Support

| Configuration | Split | Precision | Recall | F1 | FP | FN |
|---|---|---:|---:|---:|---:|---:|
| guarded lexical | calibration | 0.5556 | 0.3125 | 0.4000 | 4 | 11 |
| guarded lexical | validation | 0.6667 | 0.2500 | 0.3636 | 1 | 6 |
| raw model at exploratory threshold | calibration | 0.4211 | 1.0000 | 0.5926 | 22 | 0 |
| raw model at exploratory threshold | validation | 0.3889 | 0.8750 | 0.5385 | 11 | 1 |
| combined best calibration F1 | calibration | 0.6923 | 0.5625 | 0.6207 | 4 | 7 |
| combined best calibration F1 | validation | 0.8333 | 0.6250 | 0.7143 | 1 | 3 |

Thresholds swept: 46.
Exploratory threshold: -0.44472951.
Best calibration F1 threshold: -0.44472951.
Chosen threshold: None.
Calibration criterion passed: False.
Production support remains disabled; no production integration is added by this experiment.

The exploratory combined decision adds the following over guarded lexical:
- calibration: 4 additional true positives; 0 additional false positives.
- validation: 3 additional true positives; 0 additional false positives.

Lexical false positives cannot be removed by adding an OR fallback. A failure to meet
the combined zero-FP criterion is not proof that the fallback added false positives.
The threshold is exploratory; no general entailment or production safety claim follows.

### Category Errors

| Category | TP | FP | FN | TN |
|---|---:|---:|---:|---:|
| added_exception | 0 | 0 | 0 | 2 |
| changed_condition | 0 | 0 | 0 | 1 |
| close_paraphrase | 5 | 0 | 0 | 0 |
| date | 0 | 0 | 0 | 2 |
| duration | 0 | 0 | 0 | 1 |
| grammar | 2 | 0 | 2 | 0 |
| missing_condition | 0 | 0 | 0 | 2 |
| number | 0 | 0 | 0 | 2 |
| obsolete | 0 | 0 | 0 | 3 |
| partial | 0 | 2 | 0 | 1 |
| passive | 0 | 0 | 3 | 0 |
| percentage | 0 | 0 | 0 | 2 |
| polarity | 0 | 0 | 0 | 3 |
| reordered | 0 | 0 | 3 | 0 |
| shared_vocabulary | 0 | 1 | 0 | 1 |
| summary | 4 | 0 | 0 | 0 |
| synonyms | 3 | 0 | 2 | 0 |
| unit | 0 | 0 | 0 | 2 |
| unrelated | 0 | 0 | 0 | 3 |
| value_binding | 0 | 0 | 0 | 1 |
| wrong_actor | 0 | 0 | 0 | 3 |
| wrong_rule | 0 | 2 | 0 | 2 |

## Threshold Sweep

Calibration-selected candidates; validation results are observational.

| Threshold | Calibration precision | Recall | F1 | FP | FN | Validation FP | Validation FN |
|---:|---:|---:|---:|---:|---:|---:|---:|
| -11.344751358032228 | 0.6000 | 0.5625 | 0.5806 | 6 | 7 | 1 | 2 |
| -11.344751358032227 | 0.6000 | 0.5625 | 0.5806 | 6 | 7 | 1 | 2 |
| -11.314417839050293 | 0.6000 | 0.5625 | 0.5806 | 6 | 7 | 1 | 2 |
| -11.090240478515625 | 0.6429 | 0.5625 | 0.6000 | 5 | 7 | 1 | 2 |
| -1.3885247707366943 | 0.6923 | 0.5625 | 0.6207 | 4 | 7 | 1 | 3 |
| -0.4447295069694519 | 0.6923 | 0.5625 | 0.6207 | 4 | 7 | 1 | 3 |
| -0.041460800915956497 | 0.6667 | 0.5000 | 0.5714 | 4 | 8 | 1 | 3 |
| 0.0053286552429199219 | 0.6364 | 0.4375 | 0.5185 | 4 | 9 | 1 | 3 |
| 0.73023629188537598 | 0.6364 | 0.4375 | 0.5185 | 4 | 9 | 1 | 3 |
| 2.2040750980377197 | 0.6000 | 0.3750 | 0.4615 | 4 | 10 | 1 | 3 |
| 2.5299105644226074 | 0.6000 | 0.3750 | 0.4615 | 4 | 10 | 1 | 3 |
| 3.69020676612854 | 0.6000 | 0.3750 | 0.4615 | 4 | 10 | 1 | 3 |
| 4.6905708312988281 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 3 |
| 4.7697334289550781 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 3 |
| 5.4642858505249023 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 5 |
| 5.7864446640014648 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 5 |
| 6.0021591186523438 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 6.0887880325317383 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 6.3263583183288574 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 6.417177677154541 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 6.4222917556762695 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 6.7240419387817383 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 6.8236312866210938 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 7.3345308303833008 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 7.3734970092773438 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 7.4668455123901367 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 7.6901617050170898 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 7.8803939819335938 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.1959352493286133 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.2131099700927734 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.2620887756347656 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.512690544128418 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.536229133605957 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.6581497192382812 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 8.9920749664306641 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.07958984375 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.0857620239257812 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.3775930404663086 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.5204982757568359 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.6871833801269531 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.7706165313720703 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.8042116165161133 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.8339195251464844 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.8767299652099609 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.8875598907470703 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |
| 9.8875598907470721 | 0.5556 | 0.3125 | 0.4000 | 4 | 11 | 1 | 6 |

## Limitations

- This small hand-authored set is not a general safety guarantee or a private benchmark estimate.
- The model was trained for relevance; topical overlap can score above valid paraphrases.
- The experimental guard reuses repair checks for actors, predicates, values and qualifiers;
  exact condition payload comparison adds conservatism. Passive voice and reordered clauses
  may be rejected. This does not solve general actor binding or condition entailment.
- Guarded lexical here includes these additional experimental guards. It is not the production
  baseline or directly comparable to previously reported private metrics.
- Body statements are scored independently; no table flattening or retrieval changes are made.
- Citation support is per claim and per cited authoritative chunk. Uncited support only makes
  citation repair eligible; it never validates the original citation.
- No private text, Ollama, external inference, or private evaluation was used.
