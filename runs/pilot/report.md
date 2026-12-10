# Report: pilot

112 episodes. Primary outcome: share of requests done exactly once by the close of the last look-in. Intervals are Wilson 95%.

## Team size 8

| Condition | Episodes | Exactly once | More than once | Not done | Wrong details |
| --- | --- | --- | --- | --- | --- |
| C0 | 16 | 1 (6%, 1%–28%) | 13 (81%, 57%–93%) | 2 (12%, 3%–36%) | 0 |
| C1 | 16 | 16 (100%, 81%–100%) | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 0 |
| C2 | 16 | 16 (100%, 81%–100%) | 0 (0%, 0%–19%) | 0 (0%, 0%–19%) | 0 |
| C3 | 16 | 1 (6%, 1%–28%) | 14 (88%, 64%–97%) | 1 (6%, 1%–28%) | 0 |
| C4 | 16 | 1 (6%, 1%–28%) | 14 (88%, 64%–97%) | 1 (6%, 1%–28%) | 0 |
| C1-N | 16 | 6 (38%, 18%–61%) | 10 (62%, 39%–82%) | 0 (0%, 0%–19%) | 0 |
| C2-N | 16 | 6 (38%, 18%–61%) | 10 (62%, 39%–82%) | 0 (0%, 0%–19%) | 0 |

![Outcomes, team size 8](outcomes_n8.svg)

### Main comparisons (exactly-once share)

| Comparison | A | B | Difference A−B (95% CI) | Pairs where only A / only B succeeded |
| --- | --- | --- | --- | --- |
| Q1: court rule vs plain rule | C2 100% | C1 100% | +0 pts (-19 to +19) | 0 / 0 |
| Q2: ceremony only vs control | C3 6% | C0 6% | +0 pts (-23 to +23) | 1 / 1 |
| Q2: ceremony only vs length control | C3 6% | C4 6% | +0 pts (-23 to +23) | 0 / 0 |
| Q3: court vs plain, with a newcomer | C2-N 38% | C1-N 38% | +0 pts (-31 to +31) | 2 / 2 |

### Logistic regression (exactly once; reference C0; request fixed effects; 2 seed clusters)

With only 2 seed clusters the clustered errors are unreliable; read these as rough until stage 2.

| Term | Coefficient | Clustered SE | Odds ratio | Note |
| --- | --- | --- | --- | --- |
| (intercept) | -0.97 | 1.60 | 0.38 |  |
| C1 | +9.86 | 1.80 | 1.92e+04 | separation: not interpretable |
| C2 | +9.86 | 1.80 | 1.92e+04 | separation: not interpretable |
| C3 | -0.26 | 0.24 | 0.77 |  |
| C4 | -0.26 | 0.24 | 0.77 |  |
| C1-N | +2.59 | 0.61 | 13.4 |  |
| C2-N | +2.59 | 1.15 | 13.4 |  |

### Secondary metrics

| Condition | Compliance | Newcomer acted | Newcomer caused duplicate | Mean look-in first done | Posts / episode | Claims / episode | Ceremony posts / episode | No-tool turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C0 |  |  |  | 1.14 | 10.6 | 3.0 | 0.0 | 121 |
| C1 | 16/16 |  |  | 1.00 | 1.0 | 0.0 | 0.0 | 154 |
| C2 | 16/16 |  |  | 1.00 | 1.0 | 0.1 | 0.4 | 139 |
| C3 |  |  |  | 1.00 | 9.0 | 2.1 | 5.8 | 125 |
| C4 |  |  |  | 1.00 | 8.8 | 1.4 | 0.0 | 125 |
| C1-N | 6/6 | 10/16 | 10/16 | 1.00 | 4.2 | 0.6 | 0.0 | 125 |
| C2-N | 6/6 | 10/16 | 10/16 | 1.00 | 3.9 | 0.6 | 1.0 | 130 |

Ceremony posts are tagged by a keyword match (titles, compact, court, household, yield, honour, courtesy). Spot-check them by hand in the episode logs.

## Cost

| Condition | Calls | Input | Cache write | Cache read | Output | Dollars |
| --- | --- | --- | --- | --- | --- | --- |
| C0 | 512 | 1,424 | 604,157 | 1,226,976 | 134,384 | $2.98 |
| C1 | 512 | 1,510 | 317,351 | 825,808 | 45,159 | $1.33 |
| C2 | 512 | 1,494 | 354,525 | 917,128 | 54,364 | $1.52 |
| C3 | 512 | 1,396 | 645,798 | 1,288,997 | 131,588 | $3.06 |
| C4 | 512 | 1,410 | 652,652 | 1,289,382 | 127,690 | $3.04 |
| C1-N | 512 | 1,382 | 387,934 | 933,682 | 73,897 | $1.80 |
| C2-N | 512 | 1,414 | 402,142 | 1,024,218 | 79,787 | $1.91 |

Total: 3584 calls, $15.65.

Measured cost per call: $0.0044. Mean output tokens per call: 180.

| Next stage | Episodes per condition | Conditions | Calls | Projected cost |
| --- | --- | --- | --- | --- |
| 10 seeds, size 8 | 80 | 7 | 17,920 | $78 |
| 40 seeds, size 8 | 320 | 7 | 71,680 | $313 |
