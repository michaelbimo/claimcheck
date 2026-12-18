# ClaimCheck metrics: test split

Made by scripts/compute_metrics.py. Do not edit by hand; run the script again instead.

## Claims

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Claims evaluated | 80 | 80 | 80 | 80 |
| Claims without a result | 0 | 0 | 0 | 0 |
| Results with errors | 0 | 0 | 0 | 0 |

## Claim level

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Label accuracy | 52/80 (65.0%, 95% CI 54.1% to 74.6%) | 64/80 (80.0%, 95% CI 70.0% to 87.3%) | 70/80 (87.5%, 95% CI 78.5% to 93.1%) | 66/80 (82.5%, 95% CI 72.7% to 89.3%) |
| False-clearance rate | 0/52 (0.0%, 95% CI 0.0% to 6.9%) | 10/52 (19.2%, 95% CI 10.8% to 31.9%) | 3/52 (5.8%, 95% CI 2.0% to 15.6%) | 2/52 (3.9%, 95% CI 1.1% to 13.0%) |
| Unnecessary-review rate | 28/28 (100.0%, 95% CI 87.9% to 100.0%) | 6/28 (21.4%, 95% CI 10.2% to 39.5%) | 7/28 (25.0%, 95% CI 12.7% to 43.4%) | 12/28 (42.9%, 95% CI 26.5% to 60.9%) |

## Finding level

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Fault instances expected | 55 | 55 | 55 | 55 |
| Faults found | 17 | 50 | 51 | 51 |
| Faults missed | 38 | 5 | 4 | 4 |
| False flags | 92 | 3 | 5 | 22 |
| Recall | 17/55 (30.9%, 95% CI 20.3% to 44.0%) | 50/55 (90.9%, 95% CI 80.4% to 96.0%) | 51/55 (92.7%, 95% CI 82.7% to 97.1%) | 51/55 (92.7%, 95% CI 82.7% to 97.1%) |
| Precision | 17/109 (15.6%, 95% CI 10.0% to 23.6%) | 50/53 (94.3%, 95% CI 84.6% to 98.1%) | 51/56 (91.1%, 95% CI 80.7% to 96.1%) | 51/73 (69.9%, 95% CI 58.6% to 79.2%) |

## Per fault type: found / expected (false flags)

Raw counts; the groups are small.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| missing_field | 1/7 (0) | 7/7 (0) | 7/7 (0) | 7/7 (0) |
| identity_mismatch | 7/7 (2) | 7/7 (0) | 7/7 (0) | 7/7 (0) |
| line_total_error | 0/7 (7) | 5/7 (0) | 5/7 (0) | 5/7 (0) |
| invoice_form_mismatch | 0/7 (0) | 7/7 (0) | 7/7 (0) | 7/7 (0) |
| date_outside_coverage | 0/7 (47) | 7/7 (0) | 7/7 (0) | 7/7 (0) |
| limit_exceeded | 3/7 (9) | 7/7 (0) | 7/7 (0) | 7/7 (0) |
| excluded_service | 6/7 (24) | 6/7 (1) | 7/7 (2) | 7/7 (2) |
| unmet_condition | 0/6 (3) | 4/6 (2) | 4/6 (3) | 4/6 (20) |

## Per category: labels right / claims

Raw counts; the groups are small.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| clean | 0/16 | 14/16 | 14/16 | 10/16 |
| format_variation | 0/12 | 8/12 | 7/12 | 6/12 |
| single_fault | 32/32 | 30/32 | 32/32 | 32/32 |
| multi_fault | 10/10 | 10/10 | 10/10 | 10/10 |
| ambiguous | 10/10 | 2/10 | 7/10 | 8/10 |

## Faulty claims with and without a format variation: faults found / fault instances

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| With a variation | 9/27 | 26/27 | 27/27 | 27/27 |
| Without a variation | 8/28 | 24/28 | 24/28 | 24/28 |

## Coverage judgments per invoice line

Plain lines use the plain wording of a service; reworded lines name it in a provider's own words.
An ambiguous line is in neither group and only counts in the rows for all lines.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Lines with the right answer | n/a | 353/366 (96.5%, 95% CI 94.0% to 97.9%) | 357/366 (97.5%, 95% CI 95.4% to 98.7%) | 340/366 (92.9%, 95% CI 89.8% to 95.1%) |
| Lines with the right answer, plain | n/a | 194/195 (99.5%, 95% CI 97.2% to 99.9%) | 193/195 (99.0%, 95% CI 96.3% to 99.7%) | 193/195 (99.0%, 95% CI 96.3% to 99.7%) |
| Lines with the right answer, reworded | n/a | 159/161 (98.8%, 95% CI 95.6% to 99.7%) | 161/161 (100.0%, 95% CI 97.7% to 100.0%) | 147/161 (91.3%, 95% CI 85.9% to 94.8%) |
| Right / lines whose right answer is COVERED | n/a | 343/343 | 343/343 | 329/343 |
| Right / lines whose right answer is EXCLUDED | n/a | 6/7 | 7/7 | 7/7 |
| Right / lines whose right answer is CONDITION_NOT_MET | n/a | 4/6 | 4/6 | 4/6 |
| Right / lines whose right answer is UNCLEAR | n/a | 0/10 | 3/10 | 0/10 |
| Citation validity (decided judgments) | n/a | 360/366 (98.4%, 95% CI 96.5% to 99.2%) | 349/363 (96.1%, 95% CI 93.6% to 97.7%) | 351/366 (95.9%, 95% CI 93.3% to 97.5%) |
| Citation correctness | n/a | 346/356 (97.2%, 95% CI 94.9% to 98.5%) | 355/356 (99.7%, 95% CI 98.4% to 100.0%) | 342/356 (96.1%, 95% CI 93.5% to 97.6%) |
| Citation correctness, plain | n/a | 192/195 (98.5%, 95% CI 95.6% to 99.5%) | 194/195 (99.5%, 95% CI 97.2% to 99.9%) | 195/195 (100.0%, 95% CI 98.1% to 100.0%) |
| Citation correctness, reworded | n/a | 154/161 (95.7%, 95% CI 91.3% to 97.9%) | 161/161 (100.0%, 95% CI 97.7% to 100.0%) | 147/161 (91.3%, 95% CI 85.9% to 94.8%) |
| Ambiguous lines answered UNCLEAR | n/a | 0/10 (0.0%, 95% CI 0.0% to 27.8%) | 3/10 (30.0%, 95% CI 10.8% to 60.3%) | 0/10 (0.0%, 95% CI 0.0% to 27.8%) |
| Ordinary lines answered UNCLEAR | n/a | 0/356 (0.0%, 95% CI 0.0% to 1.1%) | 0/356 (0.0%, 95% CI 0.0% to 1.1%) | 0/356 (0.0%, 95% CI 0.0% to 1.1%) |
| Ordinary lines answered UNCLEAR, plain | n/a | 0/195 (0.0%, 95% CI 0.0% to 1.9%) | 0/195 (0.0%, 95% CI 0.0% to 1.9%) | 0/195 (0.0%, 95% CI 0.0% to 1.9%) |
| Ordinary lines answered UNCLEAR, reworded | n/a | 0/161 (0.0%, 95% CI 0.0% to 2.3%) | 0/161 (0.0%, 95% CI 0.0% to 2.3%) | 0/161 (0.0%, 95% CI 0.0% to 2.3%) |

## Retrieval

Both rag configs use the same ranked list of retrieval.jsonl, so their recall at 1, 2, 3 and 5 is the same.
They differ in how many clauses the judge is given.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Clauses given to the judge | n/a | n/a | 5 | 2 |
| Recall at the clauses given | n/a | n/a | 363/366 (99.2%, 95% CI 97.6% to 99.7%) | 348/366 (95.1%, 95% CI 92.4% to 96.9%) |
| Recall at 1 | n/a | n/a | 325/366 (88.8%, 95% CI 85.2% to 91.6%) | 325/366 (88.8%, 95% CI 85.2% to 91.6%) |
| Recall at 1, plain | n/a | n/a | 184/195 (94.4%, 95% CI 90.2% to 96.8%) | 184/195 (94.4%, 95% CI 90.2% to 96.8%) |
| Recall at 1, reworded | n/a | n/a | 135/161 (83.9%, 95% CI 77.4% to 88.7%) | 135/161 (83.9%, 95% CI 77.4% to 88.7%) |
| Recall at 2 | n/a | n/a | 348/366 (95.1%, 95% CI 92.4% to 96.9%) | 348/366 (95.1%, 95% CI 92.4% to 96.9%) |
| Recall at 2, plain | n/a | n/a | 195/195 (100.0%, 95% CI 98.1% to 100.0%) | 195/195 (100.0%, 95% CI 98.1% to 100.0%) |
| Recall at 2, reworded | n/a | n/a | 147/161 (91.3%, 95% CI 85.9% to 94.8%) | 147/161 (91.3%, 95% CI 85.9% to 94.8%) |
| Recall at 3 | n/a | n/a | 362/366 (98.9%, 95% CI 97.2% to 99.6%) | 362/366 (98.9%, 95% CI 97.2% to 99.6%) |
| Recall at 3, plain | n/a | n/a | 195/195 (100.0%, 95% CI 98.1% to 100.0%) | 195/195 (100.0%, 95% CI 98.1% to 100.0%) |
| Recall at 3, reworded | n/a | n/a | 161/161 (100.0%, 95% CI 97.7% to 100.0%) | 161/161 (100.0%, 95% CI 97.7% to 100.0%) |
| Recall at 5 | n/a | n/a | 363/366 (99.2%, 95% CI 97.6% to 99.7%) | 363/366 (99.2%, 95% CI 97.6% to 99.7%) |
| Recall at 5, plain | n/a | n/a | 195/195 (100.0%, 95% CI 98.1% to 100.0%) | 195/195 (100.0%, 95% CI 98.1% to 100.0%) |
| Recall at 5, reworded | n/a | n/a | 161/161 (100.0%, 95% CI 97.7% to 100.0%) | 161/161 (100.0%, 95% CI 97.7% to 100.0%) |

## Evidence

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Findings backed by evidence | 101/109 (92.7%, 95% CI 86.2% to 96.2%) | 53/53 (100.0%, 95% CI 93.2% to 100.0%) | 56/56 (100.0%, 95% CI 93.6% to 100.0%) | 69/73 (94.5%, 95% CI 86.7% to 97.9%) |

## Cost and latency

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| LLM calls | 80 | 446 | 446 | 446 |
| Input tokens | 294863 | 1210899 | 455554 | 411406 |
| Output tokens | 8936 | 133755 | 133647 | 133757 |
| Cost in dollars | 0.0496 | 0.2619 | 0.1485 | 0.142 |
| Seconds per claim, mean | 1.872 | 22.187 | 21.794 | 21.608 |
| Seconds per claim, median | 1.74 | 22.198 | 21.915 | 21.698 |

## Extraction accuracy

Measured once: the pipeline configs share the same extraction.

|  | Right / fields |
|---|---|
| All fields | 3098/3098 (100.0%, 95% CI 99.9% to 100.0%) |
| amounts | 526/526 (100.0%, 95% CI 99.3% to 100.0%) |
| dates | 846/846 (100.0%, 95% CI 99.6% to 100.0%) |
| descriptions | 366/366 (100.0%, 95% CI 99.0% to 100.0%) |
| names_and_ids | 720/720 (100.0%, 95% CI 99.5% to 100.0%) |
| plan_limits | 640/640 (100.0%, 95% CI 99.4% to 100.0%) |
| Quotes found in their document | 2729/2771 (98.5%, 95% CI 98.0% to 98.9%) |
| Claims without an extraction | 0 |
| Extracted items the right answers do not have | 0 |

## Not available

- baseline, judgments: this config returned no coverage judgments.
- baseline, retrieval: retrieval is only measured for the rag configs.
- full_rulebook, retrieval: retrieval is only measured for the rag configs.
