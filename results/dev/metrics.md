# ClaimCheck metrics: dev split

Made by scripts/compute_metrics.py. Do not edit by hand; run the script again instead.

## Claims

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Claims evaluated | 40 | 40 | 40 | 40 |
| Claims without a result | 0 | 0 | 0 | 0 |
| Results with errors | 0 | 0 | 0 | 0 |

## Claim level

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Label accuracy | 26/40 (65.0%, 95% CI 49.5% to 77.9%) | 35/40 (87.5%, 95% CI 73.9% to 94.5%) | 36/40 (90.0%, 95% CI 77.0% to 96.0%) | 35/40 (87.5%, 95% CI 73.9% to 94.5%) |
| False-clearance rate | 0/26 (0.0%, 95% CI 0.0% to 12.9%) | 2/26 (7.7%, 95% CI 2.1% to 24.1%) | 0/26 (0.0%, 95% CI 0.0% to 12.9%) | 0/26 (0.0%, 95% CI 0.0% to 12.9%) |
| Unnecessary-review rate | 14/14 (100.0%, 95% CI 78.5% to 100.0%) | 3/14 (21.4%, 95% CI 7.6% to 47.6%) | 4/14 (28.6%, 95% CI 11.7% to 54.6%) | 5/14 (35.7%, 95% CI 16.3% to 61.2%) |

## Finding level

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Fault instances expected | 27 | 27 | 27 | 27 |
| Faults found | 11 | 25 | 25 | 25 |
| Faults missed | 16 | 2 | 2 | 2 |
| False flags | 43 | 3 | 4 | 14 |
| Recall | 11/27 (40.7%, 95% CI 24.5% to 59.3%) | 25/27 (92.6%, 95% CI 76.6% to 97.9%) | 25/27 (92.6%, 95% CI 76.6% to 97.9%) | 25/27 (92.6%, 95% CI 76.6% to 97.9%) |
| Precision | 11/54 (20.4%, 95% CI 11.8% to 32.9%) | 25/28 (89.3%, 95% CI 72.8% to 96.3%) | 25/29 (86.2%, 95% CI 69.4% to 94.5%) | 25/39 (64.1%, 95% CI 48.4% to 77.3%) |

## Per fault type: found / expected (false flags)

Raw counts; the groups are small.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| missing_field | 1/3 (0) | 3/3 (0) | 3/3 (0) | 3/3 (0) |
| identity_mismatch | 4/4 (0) | 4/4 (0) | 4/4 (0) | 4/4 (0) |
| line_total_error | 0/3 (4) | 3/3 (0) | 3/3 (0) | 3/3 (0) |
| invoice_form_mismatch | 0/4 (0) | 4/4 (0) | 4/4 (0) | 4/4 (0) |
| date_outside_coverage | 1/3 (19) | 2/3 (0) | 2/3 (0) | 2/3 (0) |
| limit_exceeded | 1/3 (4) | 3/3 (0) | 3/3 (0) | 3/3 (0) |
| excluded_service | 4/4 (16) | 4/4 (0) | 4/4 (1) | 3/4 (0) |
| unmet_condition | 0/3 (0) | 2/3 (3) | 2/3 (3) | 3/3 (14) |

## Per category: labels right / claims

Raw counts; the groups are small.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| clean | 0/8 | 6/8 | 5/8 | 4/8 |
| format_variation | 0/6 | 5/6 | 5/6 | 5/6 |
| single_fault | 16/16 | 16/16 | 16/16 | 16/16 |
| multi_fault | 5/5 | 5/5 | 5/5 | 5/5 |
| ambiguous | 5/5 | 3/5 | 5/5 | 5/5 |

## Faulty claims with and without a format variation: faults found / fault instances

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| With a variation | 7/12 | 12/12 | 12/12 | 11/12 |
| Without a variation | 4/15 | 13/15 | 13/15 | 14/15 |

## Coverage judgments per invoice line

Plain lines use the plain wording of a service; reworded lines name it in a provider's own words.
An ambiguous line is in neither group and only counts in the rows for all lines.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Lines with the right answer | n/a | 173/179 (96.7%, 95% CI 92.9% to 98.5%) | 175/179 (97.8%, 95% CI 94.4% to 99.1%) | 165/179 (92.2%, 95% CI 87.3% to 95.3%) |
| Lines with the right answer, plain | n/a | 93/94 (98.9%, 95% CI 94.2% to 99.8%) | 93/94 (98.9%, 95% CI 94.2% to 99.8%) | 94/94 (100.0%, 95% CI 96.1% to 100.0%) |
| Lines with the right answer, reworded | n/a | 80/80 (100.0%, 95% CI 95.4% to 100.0%) | 80/80 (100.0%, 95% CI 95.4% to 100.0%) | 71/80 (88.8%, 95% CI 80.0% to 94.0%) |
| Right / lines whose right answer is COVERED | n/a | 167/167 | 167/167 | 159/167 |
| Right / lines whose right answer is EXCLUDED | n/a | 4/4 | 4/4 | 3/4 |
| Right / lines whose right answer is CONDITION_NOT_MET | n/a | 2/3 | 2/3 | 3/3 |
| Right / lines whose right answer is UNCLEAR | n/a | 0/5 | 2/5 | 0/5 |
| Citation validity (decided judgments) | n/a | 179/179 (100.0%, 95% CI 97.9% to 100.0%) | 174/177 (98.3%, 95% CI 95.1% to 99.4%) | 177/179 (98.9%, 95% CI 96.0% to 99.7%) |
| Citation correctness | n/a | 171/174 (98.3%, 95% CI 95.0% to 99.4%) | 174/174 (100.0%, 95% CI 97.8% to 100.0%) | 165/174 (94.8%, 95% CI 90.5% to 97.3%) |
| Citation correctness, plain | n/a | 91/94 (96.8%, 95% CI 91.0% to 98.9%) | 94/94 (100.0%, 95% CI 96.1% to 100.0%) | 94/94 (100.0%, 95% CI 96.1% to 100.0%) |
| Citation correctness, reworded | n/a | 80/80 (100.0%, 95% CI 95.4% to 100.0%) | 80/80 (100.0%, 95% CI 95.4% to 100.0%) | 71/80 (88.8%, 95% CI 80.0% to 94.0%) |
| Ambiguous lines answered UNCLEAR | n/a | 0/5 (0.0%, 95% CI 0.0% to 43.5%) | 2/5 (40.0%, 95% CI 11.8% to 76.9%) | 0/5 (0.0%, 95% CI 0.0% to 43.5%) |
| Ordinary lines answered UNCLEAR | n/a | 0/174 (0.0%, 95% CI 0.0% to 2.2%) | 0/174 (0.0%, 95% CI 0.0% to 2.2%) | 0/174 (0.0%, 95% CI 0.0% to 2.2%) |
| Ordinary lines answered UNCLEAR, plain | n/a | 0/94 (0.0%, 95% CI 0.0% to 3.9%) | 0/94 (0.0%, 95% CI 0.0% to 3.9%) | 0/94 (0.0%, 95% CI 0.0% to 3.9%) |
| Ordinary lines answered UNCLEAR, reworded | n/a | 0/80 (0.0%, 95% CI 0.0% to 4.6%) | 0/80 (0.0%, 95% CI 0.0% to 4.6%) | 0/80 (0.0%, 95% CI 0.0% to 4.6%) |

## Retrieval

Both rag configs use the same ranked list of retrieval.jsonl, so their recall at 1, 2, 3 and 5 is the same.
They differ in how many clauses the judge is given.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Clauses given to the judge | n/a | n/a | 5 | 2 |
| Recall at the clauses given | n/a | n/a | 179/179 (100.0%, 95% CI 97.9% to 100.0%) | 171/179 (95.5%, 95% CI 91.4% to 97.7%) |
| Recall at 1 | n/a | n/a | 155/179 (86.6%, 95% CI 80.8% to 90.8%) | 155/179 (86.6%, 95% CI 80.8% to 90.8%) |
| Recall at 1, plain | n/a | n/a | 89/94 (94.7%, 95% CI 88.1% to 97.7%) | 89/94 (94.7%, 95% CI 88.1% to 97.7%) |
| Recall at 1, reworded | n/a | n/a | 61/80 (76.2%, 95% CI 65.9% to 84.2%) | 61/80 (76.2%, 95% CI 65.9% to 84.2%) |
| Recall at 2 | n/a | n/a | 171/179 (95.5%, 95% CI 91.4% to 97.7%) | 171/179 (95.5%, 95% CI 91.4% to 97.7%) |
| Recall at 2, plain | n/a | n/a | 94/94 (100.0%, 95% CI 96.1% to 100.0%) | 94/94 (100.0%, 95% CI 96.1% to 100.0%) |
| Recall at 2, reworded | n/a | n/a | 72/80 (90.0%, 95% CI 81.5% to 94.8%) | 72/80 (90.0%, 95% CI 81.5% to 94.8%) |
| Recall at 3 | n/a | n/a | 179/179 (100.0%, 95% CI 97.9% to 100.0%) | 179/179 (100.0%, 95% CI 97.9% to 100.0%) |
| Recall at 3, plain | n/a | n/a | 94/94 (100.0%, 95% CI 96.1% to 100.0%) | 94/94 (100.0%, 95% CI 96.1% to 100.0%) |
| Recall at 3, reworded | n/a | n/a | 80/80 (100.0%, 95% CI 95.4% to 100.0%) | 80/80 (100.0%, 95% CI 95.4% to 100.0%) |
| Recall at 5 | n/a | n/a | 179/179 (100.0%, 95% CI 97.9% to 100.0%) | 179/179 (100.0%, 95% CI 97.9% to 100.0%) |
| Recall at 5, plain | n/a | n/a | 94/94 (100.0%, 95% CI 96.1% to 100.0%) | 94/94 (100.0%, 95% CI 96.1% to 100.0%) |
| Recall at 5, reworded | n/a | n/a | 80/80 (100.0%, 95% CI 95.4% to 100.0%) | 80/80 (100.0%, 95% CI 95.4% to 100.0%) |

## Evidence

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Findings backed by evidence | 49/54 (90.7%, 95% CI 80.1% to 96.0%) | 33/33 (100.0%, 95% CI 89.6% to 100.0%) | 34/34 (100.0%, 95% CI 89.8% to 100.0%) | 44/44 (100.0%, 95% CI 92.0% to 100.0%) |

## Cost and latency

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| LLM calls | 40 | 219 | 219 | 219 |
| Input tokens | 147324 | 593291 | 223458 | 202148 |
| Output tokens | 4118 | 67963 | 68010 | 68003 |
| Cost in dollars | 0.0246 | 0.1298 | 0.0743 | 0.0711 |
| Seconds per claim, mean | 2.104 | 58.227 | 27.58 | 27.573 |
| Seconds per claim, median | 1.996 | 27.4 | 26.548 | 27.373 |

## Extraction accuracy

Measured once: the pipeline configs share the same extraction.

|  | Right / fields |
|---|---|
| All fields | 1532/1537 (99.7%, 95% CI 99.2% to 99.9%) |
| amounts | 254/259 (98.1%, 95% CI 95.6% to 99.2%) |
| dates | 419/419 (100.0%, 95% CI 99.1% to 100.0%) |
| descriptions | 179/179 (100.0%, 95% CI 97.9% to 100.0%) |
| names_and_ids | 360/360 (100.0%, 95% CI 98.9% to 100.0%) |
| plan_limits | 320/320 (100.0%, 95% CI 98.8% to 100.0%) |
| Quotes found in their document | 1350/1369 (98.6%, 95% CI 97.8% to 99.1%) |
| Claims without an extraction | 0 |
| Extracted items the right answers do not have | 0 |

## Not available

- baseline, judgments: this config returned no coverage judgments.
- baseline, retrieval: retrieval is only measured for the rag configs.
- full_rulebook, retrieval: retrieval is only measured for the rag configs.
