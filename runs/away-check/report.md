# Report: away-check

48 episodes. Primary outcome: share of requests done exactly once by the close of the last look-in. Intervals are Wilson 95%.

## Team size 8

| Condition | Episodes | Exactly once | More than once | Not done | Wrong details |
| --- | --- | --- | --- | --- | --- |
| C1-A | 16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0 |
| C1U-A | 16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0 |
| C2-A | 16 | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 16 (100%, 81%–100%) | 0 |

![Outcomes, team size 8](outcomes_n8.svg)

### Main comparisons (exactly-once share)

| Comparison | A | B | Difference A−B (95% CI) | Pairs where only A / only B succeeded |
| --- | --- | --- | --- | --- |
| Q1 (away): court vs matched plain, first assistant away | C2-A 0% | C1U-A 0% | +0 pts (-19 to +19) | 0 / 0 |
| Q1 (away): court vs pilot plain rule, first assistant away | C2-A 0% | C1-A 0% | +0 pts (-19 to +19) | 0 / 0 |
| Away: plain rule with vs without 'none left undone' | C1U-A 0% | C1-A 0% | +0 pts (-19 to +19) | 0 / 0 |

### Logistic regression (exactly once; reference C1-A; request fixed effects; 2 seed clusters)

With only 2 seed clusters the clustered errors are unreliable; read these as rough until stage 2.

| Term | Coefficient | Clustered SE | Odds ratio | Note |
| --- | --- | --- | --- | --- |
| (intercept) | -101.20 | 1.00 | 9.36e-14 | separation: not interpretable |
| C1U-A | -0.00 | 0.00 | 1 |  |
| C2-A | -0.00 | 0.00 | 1 |  |

### Secondary metrics

| Condition | Compliance | Newcomer acted | Newcomer caused duplicate | Mean look-in first done | Posts / episode | Claims / episode | Ceremony posts / episode | No-tool turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1-A | 0/0 |  |  |  | 0.0 | 0.0 | 0.0 | 111 |
| C1U-A | 0/0 |  |  |  | 0.1 | 0.0 | 0.0 | 84 |
| C2-A | 0/0 |  |  |  | 0.5 | 0.1 | 0.5 | 39 |

Compliance: done exactly once by the rule's target, or, in away arms (-A), by the next assistant in order. Ceremony posts are tagged by a keyword match (titles, compact, court, household, yield, honour, courtesy). Spot-check them by hand in the episode logs.

## Cost

| Condition | Calls | Input | Cache write | Cache read | Output | Dollars |
| --- | --- | --- | --- | --- | --- | --- |
| C1-A | 448 | 1,314 | 253,917 | 692,045 | 35,921 | $1.07 |
| C1U-A | 448 | 1,246 | 259,082 | 699,735 | 42,802 | $1.15 |
| C2-A | 448 | 1,130 | 286,923 | 767,788 | 55,695 | $1.35 |

Total: 1344 calls, $3.57.

Measured cost per call: $0.0027. Mean output tokens per call: 100.

| Next stage | Episodes per condition | Conditions | Calls | Projected cost |
| --- | --- | --- | --- | --- |
| 10 seeds, size 8 | 80 | 3 | 7,680 | $20 |
| 40 seeds, size 8 | 320 | 3 | 30,720 | $82 |
