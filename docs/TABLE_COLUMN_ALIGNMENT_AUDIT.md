# Table column alignment audit

Decision **RELATIVE_RANKING_ONLY**. Correct columns frequently rank near the top, especially with row/value context, but missing properties and wrong columns can receive larger margins than correct mappings. No safe abstention criterion is established. No production implementation is warranted.

## Frozen control set and components

Used 16 existing question components across 12 table scopes: AR10, AR06, AR08, Q010, Q021, AR05 and held-out N8, Q001, Q025, Q012, Q020, Q022. Existing question_components was copied exactly without changing its split behavior. Comma-linked amount/timing or acknowledgement/update requests therefore sometimes remain combined. Measurement references list multiple acceptable contributing columns where appropriate; a top-one contributing column is not a complete answer.

Thirty-nine logical selected rows yield 125 column candidates after deduplicating physical coordinates and retaining every contributing E-ID alias. All selected row fields remain attached to each candidate. Row-key columns are included as hard negatives. Table IDs are source/chunk-local, not globally interchangeable. Authority metadata and full selected rows remain in the source artifacts; no new evidence source is created.

Two AR10 Frequency fields are separate original-row provenance diagnostics. They were not selected evidence, never enter primary alignment metrics and cannot support an answer. No missing hospitality row or tax/payroll fact is recovered from unselected parent-table content.

## Candidate formatting and scorer

A is the exact column header. B is deterministic JSON containing row-key header/value and column header. C adds the cell value. D adds section path to B. Full-row comparison uses the full selected field dictionary as JSON, preserving column distinctions. Each candidate keeps its source/page/table/row coordinate and full-row reference. Values are never detached from row identity.

The existing cross-encoder/ms-marco-MiniLM-L-6-v2 scored 574 unique query/candidate pairs in the existing offline API environment. No new model/dependency or Llama call was introduced. Duplicate header-only pairs are cached. No absolute score threshold, spelling correction, synonym rule or model tuning was used.

## Measurement conventions

Column rankings aggregate by exact header with maximum score across available selected rows. This separates property ranking from row ranking. Raw row/column rankings and every same-table negative are in JSON. Row ties, especially under header-only scoring, are deterministic presentation choices rather than evidence of row discrimination. Held-out references are measurement-only and never influence candidate construction or scoring.

COLUMN_DIRECT references are four clean single-property mappings. COLUMN_PARTIAL references are six multi-property or incomplete requests. Q010 and Q025 are ambiguous, three components have no table property (N8 donation, AR10 deletion persistence, AR08 tax/payroll), and AR08’s combined amount/payment request includes an opaque header. Human state labels do not authorize runtime acceptance.

| Case / component | Text | Requested subject / value | Reference state | Expected contributing columns |
|---|---|---|---|---|
| N8 / 0 | How many annual leave days can an employee donate to a colleague | annual leave donation / transfer quantity | COLUMN_MISSING | None |
| Q010 / 0 | How long must Atlas retain the relevant data | Atlas data / duration | COLUMN_AMBIGUOUS | Default retention, Client-configurable minimum |
| Q001 / 0 | How many annual leave days do employees of 1 year receive | employee at 1 year / days | COLUMN_DIRECT | Annual leave (working days) |
| Q025 / 0 | How does the current annual leave policy differ from the superseded version | current versus superseded policy / multiple differences | COLUMN_AMBIGUOUS | Annual leave (working days), Carry-over cap |
| AR10 / 0 | After data is deleted from the live system, will it disappear immediately from backups, | live-deleted data in backups / persistence | COLUMN_MISSING | None |
| AR10 / 1 | what is the retention period for each type of backup | backup types / duration | COLUMN_DIRECT | Retention |
| AR06 / 0 | What is the maximum limit of hotel accommodation per night and customer hospitality per person, | hotel and customer hospitality / amount per night/person | COLUMN_PARTIAL | Domestic (EGP), International (USD) |
| AR06 / 1 | what documents are required for each | each hotel/hospitality category / documentation | COLUMN_PARTIAL | Receipt required |
| AR08 / 0 | What is the value of a referral bonus for a candidate selected for a Senior position, when are its installments paid out, | Senior referral bonus / amount and installment timing | COLUMN_OPAQUE | Bonus (EGP) |
| AR08 / 1 | does it subject to taxation and through which channel is it disbursed | referral bonus / tax/payroll channel | COLUMN_MISSING | None |
| Q021 / 0 | What reimbursement limits and receipt requirements apply to the listed expense categories | listed expense categories / amount plus receipts | COLUMN_PARTIAL | Domestic (EGP), International (USD), Receipt required |
| AR05 / 0 | What is the targeted time for acknowledging receipt of the report in a classified incident categorized as SEV2, what are the update frequencies, | SEV2 incident / ack deadline and update cadence | COLUMN_PARTIAL | Ack target, Update cadence |
| AR05 / 1 | who will escalate the incident when | incident escalation / actor and timing | COLUMN_DIRECT | Escalation |
| Q012 / 0 | What determines the severity level of an incident | incident severity levels / classification criteria | COLUMN_DIRECT | Definition |
| Q020 / 0 | What response requirements apply at each incident severity level | each incident severity / response requirements | COLUMN_PARTIAL | Ack target, Update cadence, Escalation |
| Q022 / 0 | What compensation applies to overtime and on-call work | overtime and on-call work / compensation | COLUMN_PARTIAL | Allowance per week (EGP), Call-out payment |

## Relative ranking and margins

| Case / component | View | Top column / row | Correct-property rank | Top-1 score | Top-2 property score | Margin |
|---|---|---|---:|---:|---:|---:|
| N8 / 0 | A | Annual leave (working days) / 1 to 4 years | MISSING | -3.5074 | -11.0505 | 7.5432 |
| N8 / 0 | B | Annual leave (working days) / 5 to 9 years | MISSING | -3.2753 | -11.1102 | 7.8349 |
| N8 / 0 | C | Annual leave (working days) / 5 to 9 years | MISSING | -3.1403 | -10.0385 | 6.8982 |
| N8 / 0 | D | Annual leave (working days) / 10 years or more | MISSING | -3.4858 | -11.0594 | 7.5735 |
| Q010 / 0 | A | Default retention / Shipment records | 1 | -10.3010 | -11.2172 | 0.9162 |
| Q010 / 0 | B | Default retention / Shipment records | 1 | -11.1197 | -11.4142 | 0.2945 |
| Q010 / 0 | C | Default retention / Driver location history | 1 | -4.7209 | -9.0621 | 4.3411 |
| Q010 / 0 | D | Client-configurable minimum / Proof-of-delivery photographs | 1 | -9.7703 | -9.8771 | 0.1068 |
| Q001 / 0 | A | Annual leave (working days) / Less than 1 year | 1 | -0.8105 | -10.7010 | 9.8904 |
| Q001 / 0 | B | Annual leave (working days) / 1 to 4 years | 1 | 0.5228 | -10.1810 | 10.7038 |
| Q001 / 0 | C | Annual leave (working days) / Less than 1 year | 1 | 1.0644 | -7.5926 | 8.6570 |
| Q001 / 0 | D | Annual leave (working days) / 1 to 4 years | 1 | 0.1151 | -10.2296 | 10.3447 |
| Q025 / 0 | A | Annual leave (working days) / Less than 1 year | 1 | -3.0556 | -11.0385 | 7.9830 |
| Q025 / 0 | B | Annual leave (working days) / Less than 1 year | 1 | -6.1940 | -11.3674 | 5.1734 |
| Q025 / 0 | C | Annual leave (working days) / Less than 1 year | 1 | -6.3165 | -11.3439 | 5.0274 |
| Q025 / 0 | D | Annual leave (working days) / Less than 1 year | 1 | -6.1302 | -11.2896 | 5.1594 |
| AR10 / 0 | A | Backup type / Full snapshot (copy) | MISSING | -5.0510 | -6.0053 | 0.9543 |
| AR10 / 0 | B | Default retention / Deleted account data | MISSING | -7.1624 | -7.3100 | 0.1475 |
| AR10 / 0 | C | Default retention / Deleted account data | MISSING | -6.0811 | -7.0648 | 0.9837 |
| AR10 / 0 | D | Retention / Full snapshot (copy) | MISSING | -7.3716 | -7.3798 | 0.0083 |
| AR10 / 1 | A | Backup type / Full snapshot (copy) | 2 | -2.8305 | -4.2818 | 1.4513 |
| AR10 / 1 | B | Retention / Monthly archive | 1 | -0.1472 | -6.2369 | 6.0897 |
| AR10 / 1 | C | Retention / Full snapshot (copy) | 1 | 3.1823 | -3.0706 | 6.2529 |
| AR10 / 1 | D | Retention / Monthly archive | 1 | 0.3506 | 0.1430 | 0.2076 |
| AR06 / 0 | A | Category / Hotel per night | 2 | -7.8751 | -7.9078 | 0.0327 |
| AR06 / 0 | B | Domestic (EGP) / Hotel per night | 1 | -4.7900 | -4.8182 | 0.0282 |
| AR06 / 0 | C | Domestic (EGP) / Hotel per night | 1 | -2.6288 | -3.6811 | 1.0524 |
| AR06 / 0 | D | Domestic (EGP) / Hotel per night | 1 | -2.2022 | -2.3327 | 0.1304 |
| AR06 / 1 | A | Receipt required / Hotel per night | 1 | -6.1897 | -10.3674 | 4.1776 |
| AR06 / 1 | B | Receipt required / Hotel per night | 1 | -9.6826 | -11.2790 | 1.5965 |
| AR06 / 1 | C | Receipt required / Hotel per night | 1 | -9.8818 | -11.2734 | 1.3916 |
| AR06 / 1 | D | Receipt required / Hotel per night | 1 | -9.4055 | -11.1806 | 1.7751 |
| AR08 / 0 | A | Bonus (EGP) / Senior | 1 | -5.4458 | -8.2880 | 2.8422 |
| AR08 / 0 | B | Bonus (EGP) / Senior | 1 | -6.5050 | -9.3336 | 2.8286 |
| AR08 / 0 | C | Bonus (EGP) / Senior | 1 | -2.7658 | -6.9040 | 4.1382 |
| AR08 / 0 | D | Bonus (EGP) / Senior | 1 | -4.6518 | -4.6848 | 0.0330 |
| AR08 / 1 | A | Ppaidiat / Senior | MISSING | -10.3738 | -11.2579 | 0.8841 |
| AR08 / 1 | B | Role band / Senior | MISSING | -11.4139 | -11.4222 | 0.0082 |
| AR08 / 1 | C | Role band / Senior | MISSING | -11.4050 | -11.4187 | 0.0137 |
| AR08 / 1 | D | Role band / Senior | MISSING | -11.4166 | -11.4237 | 0.0071 |
| Q021 / 0 | A | Receipt required / Lunch | 1 | -3.6999 | -6.6212 | 2.9213 |
| Q021 / 0 | B | Receipt required / Lunch | 1 | -6.2503 | -11.1438 | 4.8936 |
| Q021 / 0 | C | Receipt required / Client entertainment per head | 1 | -6.1915 | -11.3055 | 5.1140 |
| Q021 / 0 | D | Receipt required / Dinner | 1 | -3.1372 | -10.1917 | 7.0545 |
| AR05 / 0 | A | Update cadence / SEV2 | 1 | -8.7059 | -9.4232 | 0.7173 |
| AR05 / 0 | B | Update cadence / SEV2 | 1 | -6.0362 | -7.6789 | 1.6427 |
| AR05 / 0 | C | Update cadence / SEV2 | 1 | -4.2804 | -6.5886 | 2.3082 |
| AR05 / 0 | D | Update cadence / SEV2 | 1 | -6.7210 | -8.3750 | 1.6540 |
| AR05 / 1 | A | Escalation / SEV2 | 1 | 1.3862 | -9.8284 | 11.2145 |
| AR05 / 1 | B | Escalation / SEV2 | 1 | -5.3886 | -11.3501 | 5.9615 |
| AR05 / 1 | C | Escalation / SEV2 | 1 | -5.8008 | -11.3372 | 5.5364 |
| AR05 / 1 | D | Escalation / SEV2 | 1 | -6.2340 | -11.3625 | 5.1286 |
| Q012 / 0 | A | Severity / SEV3 | 2 | -0.5445 | -10.8519 | 10.3074 |
| Q012 / 0 | B | Severity / SEV1 | 2 | -7.9121 | -9.3319 | 1.4197 |
| Q012 / 0 | C | Severity / SEV1 | 2 | -8.4296 | -9.5373 | 1.1077 |
| Q012 / 0 | D | Severity / SEV1 | 2 | -7.9902 | -8.8630 | 0.8728 |
| Q020 / 0 | A | Severity / SEV1 | 2 | -4.5067 | -10.4749 | 5.9682 |
| Q020 / 0 | B | Severity / SEV1 | 2 | -10.2035 | -10.3093 | 0.1058 |
| Q020 / 0 | C | Severity / SEV1 | 2 | -10.6142 | -10.6761 | 0.0619 |
| Q020 / 0 | D | Escalation / SEV1 | 1 | -10.2700 | -10.2826 | 0.0126 |
| Q022 / 0 | A | Call-out payment / Primary on-call | 1 | -8.4756 | -10.3060 | 1.8304 |
| Q022 / 0 | B | Allowance per week (EGP) / Primary on-call | 1 | -8.4553 | -9.1515 | 0.6962 |
| Q022 / 0 | C | Call-out payment / Primary on-call | 1 | -3.2877 | -8.8385 | 5.5508 |
| Q022 / 0 | D | Allowance per week (EGP) / Primary on-call | 1 | -6.7909 | -7.0056 | 0.2148 |

## Alignment metrics and context ablation

| View | Clean top-1 | Clean top-2 | Clean MRR | Held-out clean top-1 | Direct/partial contributing-column top-1 |
|---|---:|---:|---:|---:|---:|
| A | 2/4 | 4/4 | 0.750 | 1/2 | 6/10 |
| B | 3/4 | 4/4 | 0.875 | 1/2 | 8/10 |
| C | 3/4 | 4/4 | 0.875 | 1/2 | 8/10 |
| D | 3/4 | 4/4 | 0.875 | 1/2 | 9/10 |

Row context fixes AR10 retention relative to the misleading Backup type header winner. Value context increases several useful margins but also strengthens a wrong account-purge match for deletion persistence and changes Q001’s best row to Less than 1 year. Section context yields the best contributing-column top-one rate in this small set, but nearly ties Q010’s configurability/minimum column and gives AR10 retention only a small margin. No one formulation is robust enough for acceptance.

## AR10 deep trace

All selected-column rankings follow, with scores aggregated over selected rows. Frequency diagnostic scores are recorded separately below. Storage, Retention, Default retention and row-key properties remain distinct.

| Component | View | Selected column order and score |
|---|---|---|
| 0 | A | Backup type -5.0510; Storage -6.0053; Retention -6.5400; Data type -6.5674; Default retention -7.3574; Client-configurable minimum -9.7424 |
| 0 | B | Default retention -7.1624; Retention -7.3100; Storage -7.3662; Data type -7.5373; Backup type -7.6596; Client-configurable minimum -8.1983 |
| 0 | C | Default retention -6.0811; Retention -7.0648; Data type -7.7039; Backup type -7.9644; Storage -8.1294; Client-configurable minimum -8.3866 |
| 0 | D | Retention -7.3716; Data type -7.3798; Storage -7.5427; Default retention -7.6574; Client-configurable minimum -7.8120; Backup type -7.9079 |

Provenance-only Full snapshot (copy) / Frequency for component 0: A -8.5976, B -8.4119, C -8.8052, D -8.2936.

Provenance-only Full snapshot / Frequency for component 0: A -8.5976, B -8.6050, C -9.0258, D -8.5235.
| 1 | A | Backup type -2.8305; Retention -4.2818; Default retention -4.9334; Storage -8.7540; Data type -9.4225; Client-configurable minimum -11.0784 |
| 1 | B | Retention -0.1472; Backup type -6.2369; Default retention -7.4210; Storage -7.6029; Client-configurable minimum -11.3663; Data type -11.3769 |
| 1 | C | Retention 3.1823; Default retention -3.0706; Backup type -6.5925; Storage -7.5363; Client-configurable minimum -11.3856; Data type -11.4262 |
| 1 | D | Retention 0.3506; Default retention 0.1430; Client-configurable minimum 0.1070; Data type 0.0591; Backup type -6.0246; Storage -7.0018 |

Provenance-only Full snapshot (copy) / Frequency for component 1: A -10.7801, B -7.7721, C -7.6808, D -7.0723.

Provenance-only Full snapshot / Frequency for component 1: A -10.7801, B -7.8262, C -7.7021, D -7.0423.

The retention component ranks Retention first under B/C/D; A chooses Backup type and puts Retention second. The missing deletion-persistence component selects Default retention from Deleted account data under B/C, reproducing the dangerous relation confusion at column level. D chooses Retention instead, but still cannot answer persistence. None of these best-column results is direct support for the missing prose relation. JSON includes all individual row candidates and within-table rankings, including Storage and the source-local table identity.

## AR06 hotel, meals and documentation

The amount component combines hotel and customer hospitality. A chooses Category, while B/C/D choose a currency amount on the hotel row. Documentation chooses Receipt required in all four views. However, each is anaphoric and the selected rows do not include customer hospitality. No receipt/amount winner supplies that missing row. Currency headers and hotel versus meal keys remain explicit. Cross-row rankings test Lunch/Dinner alternatives without promoting them. This is COLUMN_PARTIAL, not a complete mapping.

## AR08 opaque-header guard

Ppaidiat is never corrected, renamed or assigned payment semantics. The combined amount/timing component ranks Bonus (EGP) first in every view but cannot establish installment meaning from the opaque header. For the missing tax/payroll component, header-only scoring ranks Ppaidiat first; B/C/D instead choose Role band with tiny margins. Both are forced irrelevant choices. High relative rank does not validate an opaque field. Runtime state stays UNKNOWN.

## Q010 retention and configurability

A/B/C prefer Default retention, whereas D prefers Client-configurable minimum by only 0.1074 over its nearest property. The frozen question asks how long relevant data must be retained without naming a data type or specifying default versus configurable minimum. Both properties remain separately scored; the ambiguity is not resolved by treating their values as one retention relation. Data type stays a negative key column. No column wins a direct-support decision.

## Same-table and cross-row hard negatives

All sibling selected columns, including row keys, are scored. Q012 is a particularly important held-out error: Severity ranks above Definition in every view, including a header-only margin of 10.3067. A strong topical key match is not the requested determining criteria. Q020 also selects Severity under A/B/C, despite needing response properties; D chooses Escalation, which is only one of several required properties.

Q001’s correct service row is 1 to 4 years. Header-only scoring cannot distinguish rows; value scoring chooses Less than 1 year because the same 21-day value is highly related. B/D favor the appropriate row. Wrong-row observations are reported separately from wrong-column observations. AR10 includes a different document/table’s deleted-account row as a cross-table negative. Similar retention words do not establish the requested backup relation. JSON preserves all row ties and source coordinates.

## Full row versus column comparison

| Case / component | Best full row | Best full-row score | Best C property / row | Best C score |
|---|---|---:|---|---:|
| N8 / 0 | 10 years or more | -1.5809 | Annual leave (working days) / 5 to 9 years | -3.1403 |
| Q010 / 0 | Proof-of-delivery photographs | -3.0713 | Default retention / Driver location history | -4.7209 |
| Q001 / 0 | 1 to 4 years | 2.5881 | Annual leave (working days) / Less than 1 year | 1.0644 |
| Q025 / 0 | Less than 1 year | -5.8846 | Annual leave (working days) / Less than 1 year | -6.3165 |
| AR10 / 0 | Deleted account data | -5.7487 | Default retention / Deleted account data | -6.0811 |
| AR10 / 1 | Transaction log | 4.7830 | Retention / Full snapshot (copy) | 3.1823 |
| AR06 / 0 | Hotel per night | -0.4409 | Domestic (EGP) / Hotel per night | -2.6288 |
| AR06 / 1 | Hotel per night | -8.9333 | Receipt required / Hotel per night | -9.8818 |
| AR08 / 0 | Senior | -2.7336 | Bonus (EGP) / Senior | -2.7658 |
| AR08 / 1 | Senior | -11.4038 | Role band / Senior | -11.4050 |
| Q021 / 0 | Lunch | -4.8608 | Receipt required / Client entertainment per head | -6.1915 |
| AR05 / 0 | SEV2 | -3.3254 | Update cadence / SEV2 | -4.2804 |
| AR05 / 1 | SEV2 | -6.0232 | Escalation / SEV2 | -5.8008 |
| Q012 / 0 | SEV4 | -8.8835 | Severity / SEV1 | -8.4296 |
| Q020 / 0 | SEV4 | -10.1583 | Severity / SEV1 | -10.6142 |
| Q022 / 0 | Primary on-call | -0.9894 | Call-out payment / Primary on-call | -3.2877 |

Full-row scores cannot identify which property answers a component. Column scoring makes that choice observable and can improve its rank, but does not validate relation sufficiency. Scores across formatting views are not calibrated confidence values. The full selected row remains the evidence source regardless of the scoring winner; no row field or evidence ID is dropped.

## Missing properties and safe abstention

Each of the three entirely missing components still receives a top-ranked column in every view: 3 forced false alignments per formulation if top-one ranking is interpreted as support. N8 donation consistently chooses Annual leave (working days), with margins 6.898–7.835 in B/C/D. Those exceed the B/C correct AR10 Retention margins (~6.1–6.3). Missing-property scores therefore do not naturally separate from direct mappings.

A diagnostic unanimous-header-across-four-views rule would accept 9 components. It produces 2 clearly false column alignments (N8 missing donation and Q012 wrong Severity), plus 5 ambiguous/partial/opaque components that cannot be declared complete. This rule is rejected. The safe simulation returns UNKNOWN for all 16 components because no independently supported directness criterion was found. Zero false confidence under zero emissions is not useful calibrated precision.

No margin cutoff is proposed. The observations show overlap and counterexamples, not a proof about every possible calibration design. Opaque-header and missing-property states are human audit references; the scorer does not emit those states by itself.

## Feasibility and latency

The four-view ablation used deterministic formatting, existing metadata and the existing scorer only. It processed 574 unique pairs in 4.435 seconds of warm batch scoring on the current environment, excluding model load (4.937 seconds). This is a batch audit measurement, not end-to-end query latency.

A single chosen view costs one pair per selected row-column candidate, with duplicate header-only candidates cached. In this sample the per-component candidate counts range from 3 to 24. All four views cost up to four times that before deduplication, plus optional full-row diagnostics. Cache keys must include exact question/component, formatted cell context, model/version and source/authority version. Only table-backed paths would invoke the design. Safe missing-property detection remains unresolved, so dependency-free feasibility alone is insufficient for promotion.

Warm bulk throughput was about 7.73 ms per unique pair. A rough linear extrapolation for one view at 3–24 selected candidates is approximately 23–185 ms per component, excluding model load and queueing. This is a capacity estimate from the audit batch, not a measured online latency; token lengths, hardware contention and small-batch overhead can change it.

## Stopping decision and exact next recommendation

All 160 accepted source/configuration/test hashes match. No production table extraction, prose path, retrieval, translation, packing, selector, answerability, model, budget, evidence ID or support/ranking behavior changed. No parser installation, new model, Llama, Arabic10, full suite, 35Q or deployment occurred.

Keep table alignment offline. Audit a candidate-independent missing-property and row-scope sufficiency check using frozen clean, missing, opaque and multi-property controls before setting any margin threshold. Preserve Ppaidiat as opaque, require both row and property identity, and keep compound requests incomplete until all requested properties are represented. Do not implement a table-only production candidate from relative scores alone.
