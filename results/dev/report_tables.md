# ClaimCheck report tables: dev split

Made by scripts/compute_metrics.py from the numbers of metrics.json. Do not edit by hand; run the script again instead.

## Table 1: claims and findings, all four setups

Rates are shown as rate (count/total). The first three rows also show the 95% Wilson interval in percent, in square brackets.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Label accuracy | 65.0% (26/40) [49.5, 77.9] | 65.0% (26/40) [49.5, 77.9] | 65.0% (26/40) [49.5, 77.9] | 65.0% (26/40) [49.5, 77.9] |
| False clearance | 0.0% (0/26) [0.0, 12.9] | 0.0% (0/26) [0.0, 12.9] | 0.0% (0/26) [0.0, 12.9] | 0.0% (0/26) [0.0, 12.9] |
| Unnecessary review | 100.0% (14/14) [78.5, 100.0] | 100.0% (14/14) [78.5, 100.0] | 100.0% (14/14) [78.5, 100.0] | 100.0% (14/14) [78.5, 100.0] |
| Fault recall | 0.0% (0/27) | 0.0% (0/27) | 0.0% (0/27) | 0.0% (0/27) |
| Fault precision | n/a (0 cases) | n/a (0 cases) | n/a (0 cases) | n/a (0 cases) |
| Findings backed by evidence | n/a | n/a | n/a | n/a |
| Cost per claim (USD) | n/a | n/a | n/a | n/a |
| Seconds per claim (median) | n/a | n/a | n/a | n/a |

Not run or not available:

- baseline: this config reported no findings.
- full_rulebook: this config reported no findings.
- rag: this config reported no findings.
- rag_top2: this config reported no findings.
- baseline: the LLM call log has no calls for this config.
- full_rulebook: the LLM call log has no calls for this config.
- rag: the LLM call log has no calls for this config.
- rag_top2: the LLM call log has no calls for this config.

## Table 2: coverage judgments per invoice line, the three pipeline setups

The row for all lines includes the ambiguous lines; the rows for plain and reworded lines do not.

|  | full_rulebook | rag (5 clauses) | rag_top2 (2 clauses) |
|---|---|---|---|
| Lines with the right answer, all lines | n/a | n/a | n/a |
| Lines with the right answer, plain | n/a | n/a | n/a |
| Lines with the right answer, reworded | n/a | n/a | n/a |
| Citation validity (decided judgments) | n/a | n/a | n/a |
| Citation correctness, plain | n/a | n/a | n/a |
| Citation correctness, reworded | n/a | n/a | n/a |
| Ordinary lines answered UNCLEAR by mistake, plain | n/a | n/a | n/a |
| Ordinary lines answered UNCLEAR by mistake, reworded | n/a | n/a | n/a |
| Ambiguous lines answered UNCLEAR | n/a | n/a | n/a |

Not run or not available:

- full_rulebook: this config returned no coverage judgments.
- rag: this config returned no coverage judgments.
- rag_top2: this config returned no coverage judgments.

## Table 3: retrieval recall

The numbers of the rag setup. Both rag setups use the same ranked list of retrieval.jsonl, so their recall at every k is the same.

|  | k = 1 | k = 2 (given to rag_top2) | k = 3 | k = 5 (given to rag) |
|---|---|---|---|---|
| All lines | n/a | n/a | n/a | n/a |
| Plain lines | n/a | n/a | n/a | n/a |
| Reworded lines | n/a | n/a | n/a | n/a |

Not run or not available:

- rag: retrieval.jsonl not found.
