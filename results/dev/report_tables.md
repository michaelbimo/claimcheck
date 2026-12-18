# ClaimCheck report tables: dev split

Made by scripts/compute_metrics.py from the numbers of metrics.json. Do not edit by hand; run the script again instead.

## Table 1: claims and findings, all four setups

Rates are shown as rate (count/total). The first three rows also show the 95% Wilson interval in percent, in square brackets.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Label accuracy | 65.0% (26/40) [49.5, 77.9] | 87.5% (35/40) [73.9, 94.5] | 90.0% (36/40) [77.0, 96.0] | 87.5% (35/40) [73.9, 94.5] |
| False clearance | 0.0% (0/26) [0.0, 12.9] | 7.7% (2/26) [2.1, 24.1] | 0.0% (0/26) [0.0, 12.9] | 0.0% (0/26) [0.0, 12.9] |
| Unnecessary review | 100.0% (14/14) [78.5, 100.0] | 21.4% (3/14) [7.6, 47.6] | 28.6% (4/14) [11.7, 54.6] | 35.7% (5/14) [16.3, 61.2] |
| Fault recall | 40.7% (11/27) | 92.6% (25/27) | 92.6% (25/27) | 92.6% (25/27) |
| Fault precision | 20.4% (11/54) | 89.3% (25/28) | 86.2% (25/29) | 64.1% (25/39) |
| Findings backed by evidence | 90.7% (49/54) | 100.0% (33/33) | 100.0% (34/34) | 100.0% (44/44) |
| Cost per claim (USD) | 0.0006 | 0.0032 | 0.0019 | 0.0018 |
| Seconds per claim (median) | 2.0 | 27.4 | 26.5 | 27.4 |

## Table 2: coverage judgments per invoice line, the three pipeline setups

The row for all lines includes the ambiguous lines; the rows for plain and reworded lines do not.

|  | full_rulebook | rag (5 clauses) | rag_top2 (2 clauses) |
|---|---|---|---|
| Lines with the right answer, all lines | 96.7% (173/179) | 97.8% (175/179) | 92.2% (165/179) |
| Lines with the right answer, plain | 98.9% (93/94) | 98.9% (93/94) | 100.0% (94/94) |
| Lines with the right answer, reworded | 100.0% (80/80) | 100.0% (80/80) | 88.8% (71/80) |
| Citation validity (decided judgments) | 100.0% (179/179) | 98.3% (174/177) | 98.9% (177/179) |
| Citation correctness, plain | 96.8% (91/94) | 100.0% (94/94) | 100.0% (94/94) |
| Citation correctness, reworded | 100.0% (80/80) | 100.0% (80/80) | 88.8% (71/80) |
| Ordinary lines answered UNCLEAR by mistake, plain | 0.0% (0/94) | 0.0% (0/94) | 0.0% (0/94) |
| Ordinary lines answered UNCLEAR by mistake, reworded | 0.0% (0/80) | 0.0% (0/80) | 0.0% (0/80) |
| Ambiguous lines answered UNCLEAR | 0/5 | 2/5 | 0/5 |

## Table 3: retrieval recall

The numbers of the rag setup. Both rag setups use the same ranked list of retrieval.jsonl, so their recall at every k is the same.

|  | k = 1 | k = 2 (given to rag_top2) | k = 3 | k = 5 (given to rag) |
|---|---|---|---|---|
| All lines | 86.6% (155/179) | 95.5% (171/179) | 100.0% (179/179) | 100.0% (179/179) |
| Plain lines | 94.7% (89/94) | 100.0% (94/94) | 100.0% (94/94) | 100.0% (94/94) |
| Reworded lines | 76.2% (61/80) | 90.0% (72/80) | 100.0% (80/80) | 100.0% (80/80) |
