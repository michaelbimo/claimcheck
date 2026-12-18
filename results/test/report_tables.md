# ClaimCheck report tables: test split

Made by scripts/compute_metrics.py from the numbers of metrics.json. Do not edit by hand; run the script again instead.

## Table 1: claims and findings, all four setups

Rates are shown as rate (count/total). The first three rows also show the 95% Wilson interval in percent, in square brackets.

|  | baseline | full_rulebook | rag | rag_top2 |
|---|---|---|---|---|
| Label accuracy | 65.0% (52/80) [54.1, 74.6] | 80.0% (64/80) [70.0, 87.3] | 87.5% (70/80) [78.5, 93.1] | 82.5% (66/80) [72.7, 89.3] |
| False clearance | 0.0% (0/52) [0.0, 6.9] | 19.2% (10/52) [10.8, 31.9] | 5.8% (3/52) [2.0, 15.6] | 3.9% (2/52) [1.1, 13.0] |
| Unnecessary review | 100.0% (28/28) [87.9, 100.0] | 21.4% (6/28) [10.2, 39.5] | 25.0% (7/28) [12.7, 43.4] | 42.9% (12/28) [26.5, 60.9] |
| Fault recall | 30.9% (17/55) | 90.9% (50/55) | 92.7% (51/55) | 92.7% (51/55) |
| Fault precision | 15.6% (17/109) | 94.3% (50/53) | 91.1% (51/56) | 69.9% (51/73) |
| Findings backed by evidence | 92.7% (101/109) | 100.0% (53/53) | 100.0% (56/56) | 94.5% (69/73) |
| Cost per claim (USD) | 0.0006 | 0.0033 | 0.0019 | 0.0018 |
| Seconds per claim (median) | 1.7 | 22.2 | 21.9 | 21.7 |

## Table 2: coverage judgments per invoice line, the three pipeline setups

The row for all lines includes the ambiguous lines; the rows for plain and reworded lines do not.

|  | full_rulebook | rag (5 clauses) | rag_top2 (2 clauses) |
|---|---|---|---|
| Lines with the right answer, all lines | 96.5% (353/366) | 97.5% (357/366) | 92.9% (340/366) |
| Lines with the right answer, plain | 99.5% (194/195) | 99.0% (193/195) | 99.0% (193/195) |
| Lines with the right answer, reworded | 98.8% (159/161) | 100.0% (161/161) | 91.3% (147/161) |
| Citation validity (decided judgments) | 98.4% (360/366) | 96.1% (349/363) | 95.9% (351/366) |
| Citation correctness, plain | 98.5% (192/195) | 99.5% (194/195) | 100.0% (195/195) |
| Citation correctness, reworded | 95.7% (154/161) | 100.0% (161/161) | 91.3% (147/161) |
| Ordinary lines answered UNCLEAR by mistake, plain | 0.0% (0/195) | 0.0% (0/195) | 0.0% (0/195) |
| Ordinary lines answered UNCLEAR by mistake, reworded | 0.0% (0/161) | 0.0% (0/161) | 0.0% (0/161) |
| Ambiguous lines answered UNCLEAR | 0/10 | 3/10 | 0/10 |

## Table 3: retrieval recall

The numbers of the rag setup. Both rag setups use the same ranked list of retrieval.jsonl, so their recall at every k is the same.

|  | k = 1 | k = 2 (given to rag_top2) | k = 3 | k = 5 (given to rag) |
|---|---|---|---|---|
| All lines | 88.8% (325/366) | 95.1% (348/366) | 98.9% (362/366) | 99.2% (363/366) |
| Plain lines | 94.4% (184/195) | 100.0% (195/195) | 100.0% (195/195) | 100.0% (195/195) |
| Reworded lines | 83.9% (135/161) | 91.3% (147/161) | 100.0% (161/161) | 100.0% (161/161) |
