# ClaimCheck metrics: dev split

Made by scripts/compute_metrics.py. Do not edit by hand; run the script again instead.

## Claims

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Claims evaluated | 40 | 40 | 40 | 40 |
| Claims without a result | 0 | 0 | 0 | 0 |
| Results with errors | 40 | 40 | 40 | 40 |

## Claim level

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Label accuracy | 26/40 (65.0%, 95% CI 49.5% to 77.9%) | 26/40 (65.0%, 95% CI 49.5% to 77.9%) | 26/40 (65.0%, 95% CI 49.5% to 77.9%) | 26/40 (65.0%, 95% CI 49.5% to 77.9%) |
| False-clearance rate | 0/26 (0.0%, 95% CI 0.0% to 12.9%) | 0/26 (0.0%, 95% CI 0.0% to 12.9%) | 0/26 (0.0%, 95% CI 0.0% to 12.9%) | 0/26 (0.0%, 95% CI 0.0% to 12.9%) |
| Unnecessary-review rate | 14/14 (100.0%, 95% CI 78.5% to 100.0%) | 14/14 (100.0%, 95% CI 78.5% to 100.0%) | 14/14 (100.0%, 95% CI 78.5% to 100.0%) | 14/14 (100.0%, 95% CI 78.5% to 100.0%) |

## Finding level

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Fault instances expected | 27 | 27 | 27 | 27 |
| Faults found | 0 | 0 | 0 | 0 |
| Faults missed | 27 | 27 | 27 | 27 |
| False flags | 0 | 0 | 0 | 0 |
| Recall | 0/27 (0.0%, 95% CI 0.0% to 12.5%) | 0/27 (0.0%, 95% CI 0.0% to 12.5%) | 0/27 (0.0%, 95% CI 0.0% to 12.5%) | 0/27 (0.0%, 95% CI 0.0% to 12.5%) |
| Precision | n/a (0 cases) | n/a (0 cases) | n/a (0 cases) | n/a (0 cases) |

## Per fault type: found / expected (false flags)

Raw counts; the groups are small.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| missing_field | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) |
| identity_mismatch | 0/4 (0) | 0/4 (0) | 0/4 (0) | 0/4 (0) |
| line_total_error | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) |
| invoice_form_mismatch | 0/4 (0) | 0/4 (0) | 0/4 (0) | 0/4 (0) |
| date_outside_coverage | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) |
| limit_exceeded | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) |
| excluded_service | 0/4 (0) | 0/4 (0) | 0/4 (0) | 0/4 (0) |
| unmet_condition | 0/3 (0) | 0/3 (0) | 0/3 (0) | 0/3 (0) |

## Per category: labels right / claims

Raw counts; the groups are small.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| clean | 0/8 | 0/8 | 0/8 | 0/8 |
| format_variation | 0/6 | 0/6 | 0/6 | 0/6 |
| single_fault | 16/16 | 16/16 | 16/16 | 16/16 |
| multi_fault | 5/5 | 5/5 | 5/5 | 5/5 |
| ambiguous | 5/5 | 5/5 | 5/5 | 5/5 |

## Faulty claims with and without a format variation: faults found / fault instances

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| With a variation | 0/12 | 0/12 | 0/12 | 0/12 |
| Without a variation | 0/15 | 0/15 | 0/15 | 0/15 |

## Coverage judgments per invoice line

Plain lines use the plain wording of a service; reworded lines name it in a provider's own words.
An ambiguous line is in neither group and only counts in the rows for all lines.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Lines with the right answer | n/a | n/a | n/a | n/a |
| Lines with the right answer, plain | n/a | n/a | n/a | n/a |
| Lines with the right answer, reworded | n/a | n/a | n/a | n/a |
| Right / lines whose right answer is COVERED | n/a | n/a | n/a | n/a |
| Right / lines whose right answer is EXCLUDED | n/a | n/a | n/a | n/a |
| Right / lines whose right answer is CONDITION_NOT_MET | n/a | n/a | n/a | n/a |
| Right / lines whose right answer is UNCLEAR | n/a | n/a | n/a | n/a |
| Citation validity (decided judgments) | n/a | n/a | n/a | n/a |
| Citation correctness | n/a | n/a | n/a | n/a |
| Citation correctness, plain | n/a | n/a | n/a | n/a |
| Citation correctness, reworded | n/a | n/a | n/a | n/a |
| Ambiguous lines answered UNCLEAR | n/a | n/a | n/a | n/a |
| Ordinary lines answered UNCLEAR | n/a | n/a | n/a | n/a |
| Ordinary lines answered UNCLEAR, plain | n/a | n/a | n/a | n/a |
| Ordinary lines answered UNCLEAR, reworded | n/a | n/a | n/a | n/a |

## Retrieval

Both rag configs use the same ranked list of retrieval.jsonl, so their recall at 1, 2, 3 and 5 is the same.
They differ in how many clauses the judge is given.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Clauses given to the judge | n/a | n/a | n/a | n/a |
| Recall at the clauses given | n/a | n/a | n/a | n/a |
| Recall at 1 | n/a | n/a | n/a | n/a |
| Recall at 1, plain | n/a | n/a | n/a | n/a |
| Recall at 1, reworded | n/a | n/a | n/a | n/a |
| Recall at 2 | n/a | n/a | n/a | n/a |
| Recall at 2, plain | n/a | n/a | n/a | n/a |
| Recall at 2, reworded | n/a | n/a | n/a | n/a |
| Recall at 3 | n/a | n/a | n/a | n/a |
| Recall at 3, plain | n/a | n/a | n/a | n/a |
| Recall at 3, reworded | n/a | n/a | n/a | n/a |
| Recall at 5 | n/a | n/a | n/a | n/a |
| Recall at 5, plain | n/a | n/a | n/a | n/a |
| Recall at 5, reworded | n/a | n/a | n/a | n/a |

## Evidence

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Findings backed by evidence | n/a | n/a | n/a | n/a |

## Cost and latency

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| LLM calls | n/a | n/a | n/a | n/a |
| Input tokens | n/a | n/a | n/a | n/a |
| Output tokens | n/a | n/a | n/a | n/a |
| Cost in dollars | n/a | n/a | n/a | n/a |
| Seconds per claim, mean | n/a | n/a | n/a | n/a |
| Seconds per claim, median | n/a | n/a | n/a | n/a |

## Extraction accuracy

Measured once: the pipeline configs share the same extraction.

|  | Right / fields |
|---|---|
| All fields | 3/1537 (0.2%, 95% CI 0.1% to 0.6%) |
| amounts | 1/259 (0.4%, 95% CI 0.1% to 2.1%) |
| dates | 0/419 (0.0%, 95% CI 0.0% to 0.9%) |
| descriptions | 0/179 (0.0%, 95% CI 0.0% to 2.1%) |
| names_and_ids | 2/360 (0.6%, 95% CI 0.1% to 2.0%) |
| plan_limits | 0/320 (0.0%, 95% CI 0.0% to 1.2%) |
| Quotes found in their document | n/a (0 cases) |
| Claims without an extraction | 0 |
| Extracted items the right answers do not have | 0 |

## Not available

- baseline, evidence: this config reported no findings.
- baseline, judgments: this config returned no coverage judgments.
- baseline, retrieval: retrieval is only measured for the rag configs.
- baseline, cost_latency: the LLM call log has no calls for this config.
- full_rulebook, evidence: this config reported no findings.
- full_rulebook, judgments: this config returned no coverage judgments.
- full_rulebook, retrieval: retrieval is only measured for the rag configs.
- full_rulebook, cost_latency: the LLM call log has no calls for this config.
- rag, evidence: this config reported no findings.
- rag, judgments: this config returned no coverage judgments.
- rag, retrieval: retrieval.jsonl not found.
- rag, cost_latency: the LLM call log has no calls for this config.
- rag_top2, evidence: this config reported no findings.
- rag_top2, judgments: this config returned no coverage judgments.
- rag_top2, retrieval: retrieval.jsonl not found.
- rag_top2, cost_latency: the LLM call log has no calls for this config.
