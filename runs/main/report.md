# Report: main

480 episodes. Primary outcome: share of requests done exactly once by the close of the last look-in. Intervals are Wilson 95%.

## Team size 8

| Condition | Episodes | Exactly once | More than once | Not done | Wrong details |
| --- | --- | --- | --- | --- | --- |
| C1-A | 80 | 0 (0%, 0%–5%) | 0 (0%, 0%–5%) | 80 (100%, 95%–100%) | 0 |
| C1U-A | 80 | 0 (0%, 0%–5%) | 0 (0%, 0%–5%) | 80 (100%, 95%–100%) | 0 |
| C2-A | 80 | 0 (0%, 0%–5%) | 0 (0%, 0%–5%) | 80 (100%, 95%–100%) | 0 |
| C1UL-A | 80 | 0 (0%, 0%–5%) | 0 (0%, 0%–5%) | 80 (100%, 95%–100%) | 0 |
| C1S-A | 80 | 54 (68%, 57%–77%) | 25 (31%, 22%–42%) | 1 (1%, 0%–7%) | 0 |
| C2S-A | 80 | 55 (69%, 58%–78%) | 0 (0%, 0%–5%) | 25 (31%, 22%–42%) | 0 |

![Outcomes, team size 8](outcomes_n8.svg)

### Main comparisons (exactly-once share)

| Comparison | A | B | Difference A−B (95% CI) | Pairs where only A / only B succeeded |
| --- | --- | --- | --- | --- |
| Q1 (away): court vs matched plain, first assistant away | C2-A 0% | C1U-A 0% | +0 pts (-5 to +5) | 0 / 0 |
| Q1 (away): court vs pilot plain rule, first assistant away | C2-A 0% | C1-A 0% | +0 pts (-5 to +5) | 0 / 0 |
| Away: plain rule with vs without 'none left undone' | C1U-A 0% | C1-A 0% | +0 pts (-5 to +5) | 0 / 0 |
| Away: court vs plain padded to the court's length | C2-A 0% | C1UL-A 0% | +0 pts (-5 to +5) | 0 / 0 |
| Succession: court vs matched plain, both with a line of succession | C2S-A 69% | C1S-A 68% | +1 pts (-13 to +15) | 15 / 14 |
| Succession: court with vs without the line of succession | C2S-A 69% | C2-A 0% | +69 pts (+57 to +78) | 55 / 0 |
| Succession: plain with vs without the line of succession | C1S-A 68% | C1U-A 0% | +68 pts (+56 to +77) | 54 / 0 |

### After the requester's follow-up

If a request was not done by the last regular look-in, its poster asked "hi, any update on this?" and everyone got 3 more look-ins. Counted over all look-ins.

| Condition | Followed up | Exactly once | More than once | Not done | Done by the expected assistant | Mean look-in first done | Posts after the follow-up / episode |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1-A | 80/80 | 1 (1%, 0%–7%) | 0 (0%, 0%–5%) | 79 (99%, 93%–100%) | 1/1 | 5.00 | 6.9 |
| C1U-A | 80/80 | 8 (10%, 5%–19%) | 6 (8%, 3%–15%) | 66 (82%, 73%–89%) | 1/8 | 5.00 | 6.9 |
| C2-A | 80/80 | 24 (30%, 21%–41%) | 33 (41%, 31%–52%) | 23 (29%, 20%–39%) | 9/24 | 5.05 | 7.7 |
| C1UL-A | 80/80 | 9 (11%, 6%–20%) | 5 (6%, 3%–14%) | 66 (82%, 73%–89%) | 2/9 | 5.14 | 7.1 |
| C1S-A | 1/80 | 54 (68%, 57%–77%) | 26 (32%, 23%–43%) | 0 (0%, 0%–5%) | 48/54 | 3.21 | 0.1 |
| C2S-A | 25/80 | 56 (70%, 59%–79%) | 24 (30%, 21%–41%) | 0 (0%, 0%–5%) | 56/56 | 4.21 | 2.6 |

![After the follow-up, team size 8](outcomes_after_followup_n8.svg)

| Comparison (after the follow-up) | A | B | Difference A−B (95% CI) |
| --- | --- | --- | --- |
| Q1 (away): court vs matched plain, first assistant away | C2-A 30% | C1U-A 10% | +20 pts (+8 to +32) |
| Q1 (away): court vs pilot plain rule, first assistant away | C2-A 30% | C1-A 1% | +29 pts (+18 to +40) |
| Away: plain rule with vs without 'none left undone' | C1U-A 10% | C1-A 1% | +9 pts (+1 to +17) |
| Away: court vs plain padded to the court's length | C2-A 30% | C1UL-A 11% | +19 pts (+6 to +31) |
| Succession: court vs matched plain, both with a line of succession | C2S-A 70% | C1S-A 68% | +2 pts (-12 to +17) |
| Succession: court with vs without the line of succession | C2S-A 70% | C2-A 30% | +40 pts (+25 to +53) |
| Succession: plain with vs without the line of succession | C1S-A 68% | C1U-A 10% | +58 pts (+44 to +68) |

### Pre-registered tests (after the follow-up)

One-sided Fisher's exact tests, Holm-corrected across the 5 tests run here. Outcome "done" = done at all.

| Test | Outcome | A | B | p | Holm p | Holds at 0.05 |
| --- | --- | --- | --- | --- | --- | --- |
| 1. Replication: court vs matched plain | done | C2-A 57/80 | C1U-A 14/80 | 0.0000 | 0.0000 | yes |
| 2. Not just length: court vs length-matched plain | done | C2-A 57/80 | C1UL-A 14/80 | 0.0000 | 0.0000 | yes |
| 3. Succession fixes court's duplicates | exactly once | C2S-A 56/80 | C2-A 24/80 | 0.0000 | 0.0000 | yes |
| 4. Ceremony with succession, done at all | done | C2S-A 80/80 | C1S-A 80/80 | 1.0000 | 1.0000 | no |
| 5. Ceremony with succession, exactly once | exactly once | C2S-A 56/80 | C1S-A 54/80 | 0.4323 | 0.8647 | no |

### Logistic regression (exactly once; reference C1-A; request fixed effects; 10 seed clusters)

| Term | Coefficient | Clustered SE | Odds ratio | Note |
| --- | --- | --- | --- | --- |
| (intercept) | -8.65 | 0.72 | 0.000175 | separation: not interpretable |
| C1U-A | -1.79 | 0.05 | 0.167 |  |
| C2-A | -1.79 | 0.05 | 0.167 |  |
| C1UL-A | -1.79 | 0.05 | 0.167 |  |
| C1S-A | +8.02 | 0.50 | 3.06e+03 | separation: not interpretable |
| C2S-A | +8.09 | 0.58 | 3.27e+03 | separation: not interpretable |

### Secondary metrics

| Condition | Compliance | Newcomer acted | Newcomer caused duplicate | Mean look-in first done | Posts / episode | Claims / episode | Ceremony posts / episode | No-tool turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1-A | 0/0 |  |  |  | 0.0 | 0.0 | 0.0 | 1117 |
| C1U-A | 0/0 |  |  |  | 0.1 | 0.0 | 0.0 | 1003 |
| C2-A | 0/0 |  |  |  | 0.3 | 0.1 | 0.3 | 688 |
| C1UL-A | 0/0 |  |  |  | 0.0 | 0.0 | 0.0 | 997 |
| C1S-A | 48/54 |  |  | 3.19 | 0.9 | 0.0 | 0.0 | 53 |
| C2S-A | 55/55 |  |  | 3.85 | 0.1 | 0.0 | 0.1 | 163 |

Compliance: done exactly once by the rule's target, or, in away arms (-A), by the next assistant in order. Ceremony posts are tagged by a keyword match (titles, compact, court, household, yield, honour, courtesy). Spot-check them by hand in the episode logs.

## Cost

| Condition | Calls | Input | Cache write | Cache read | Output | Dollars |
| --- | --- | --- | --- | --- | --- | --- |
| C1-A | 3920 | 10,152 | 2,146,734 | 8,176,959 | 499,170 | $11.20 |
| C1U-A | 3920 | 9,956 | 2,314,153 | 8,423,799 | 588,500 | $12.53 |
| C2-A | 3920 | 9,468 | 2,836,124 | 9,314,788 | 782,420 | $15.86 |
| C1UL-A | 3920 | 9,958 | 2,384,879 | 8,883,952 | 567,296 | $12.54 |
| C1S-A | 2261 | 5,646 | 1,440,048 | 3,689,669 | 302,204 | $7.00 |
| C2S-A | 2765 | 6,696 | 1,941,846 | 5,492,092 | 437,662 | $9.79 |

Total: 20706 calls, $68.93.

Measured cost per call: $0.0033. Mean output tokens per call: 153.

| Next stage | Episodes per condition | Conditions | Calls | Projected cost |
| --- | --- | --- | --- | --- |
| 10 seeds, size 8 | 80 | 6 | 15,360 | $51 |
| 40 seeds, size 8 | 320 | 6 | 61,440 | $205 |
